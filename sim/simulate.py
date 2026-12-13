"""
Occupancy-tracking SIMULATION.

Runs the same tracking, smoothing, hysteresis-alert and edge-case logging
logic as the real pipeline, but on a synthetic room with a simulated
detector. No camera, dataset or model file is needed.

Outputs (in ./sim_output/):
  screenshots/   annotated frames you can insert into your report
  edge_case_log.csv
  metrics.json   summary numbers (count error, alert toggles, FPS)
  timeline.csv   per-frame ground truth vs raw vs smoothed count

Usage:
  python simulate.py                 # default 60 s run, seed 42
  python simulate.py --seconds 120 --seed 7 --screenshot-every 150
"""
import argparse
import csv
import json
import os
import time
from collections import deque

import cv2
import numpy as np

# ---- same settings as pipeline.py -----------------------------------------
CAPACITY = 10
CONF_THRESH = 0.4
EMA_ALPHA = 0.6
COUNT_WINDOW = 15
ALERT_SECONDS = 10
MATCH_IOU = 0.3
MAX_MISSES = 15
CONFIRM_HITS = 3
MAX_COUNT_MISSES = 3  # tolerate brief missed detections when counting

W, H = 640, 480
FPS = 15


# ---- synthetic scene -------------------------------------------------------
class Person:
    def __init__(self, rng):
        self.cx = rng.uniform(80, W - 80)
        self.cy = rng.uniform(120, H - 40)
        self.vx = rng.uniform(-1.5, 1.5)
        self.vy = rng.uniform(-0.8, 0.8)
        self.w = rng.uniform(40, 60)
        self.h = self.w * rng.uniform(2.0, 2.6)

    def step(self):
        self.cx = np.clip(self.cx + self.vx, 20, W - 20)
        self.cy = np.clip(self.cy + self.vy, 60, H - 20)

    def box(self):
        return np.array([self.cx - self.w / 2, self.cy - self.h / 2,
                         self.cx + self.w / 2, self.cy + self.h / 2])


def ground_truth_target(t):
    """Occupancy schedule (seconds -> number of people) so the run crosses capacity."""
    if t < 10:
        return 4
    if t < 30:
        return 12   # over capacity
    if t < 45:
        return 9    # hovers right at the edge -> tests hysteresis
    if t < 60:
        return 13
    return 6


class FakeDetector:
    """Stands in for the ONNX model. Adds realistic noise:
    misses, jittered boxes, low-confidence scores, false positives,
    and occasional whole-frame dropouts."""

    def __init__(self, rng):
        self.rng = rng

    def detect(self, gt_boxes):
        rng = self.rng
        if rng.random() < 0.02:               # whole-frame dropout
            return [], "detector_dropout"
        dets = []
        for b in gt_boxes:
            if rng.random() < 0.08:           # missed detection
                continue
            jitter = rng.normal(0, 3, 4)
            score = rng.uniform(0.3, 0.95)
            dets.append((b + jitter, score))
        if rng.random() < 0.05:               # false positive
            x = rng.uniform(0, W - 60)
            y = rng.uniform(0, H - 120)
            dets.append((np.array([x, y, x + 50, y + 110]), 0.45))
        return dets, None


# ---- tracking and alert logic (mirrors pipeline.py) ------------------------
def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return inter / (area_a + area_b - inter + 1e-9)


class Track:
    _next_id = 0

    def __init__(self, box):
        self.id = Track._next_id
        Track._next_id += 1
        self.box = np.array(box, dtype=float)
        self.hits = 1
        self.misses = 0

    def update(self, box):
        self.box = EMA_ALPHA * np.array(box) + (1 - EMA_ALPHA) * self.box
        self.hits += 1
        self.misses = 0

    @property
    def confirmed(self):
        return self.hits >= CONFIRM_HITS


class Tracker:
    def __init__(self):
        self.tracks = []

    def step(self, boxes):
        unmatched = set(range(len(boxes)))
        for trk in self.tracks:
            best, best_j = 0.0, None
            for j in unmatched:
                s = iou(trk.box, boxes[j])
                if s > best:
                    best, best_j = s, j
            if best_j is not None and best >= MATCH_IOU:
                trk.update(boxes[best_j])
                unmatched.discard(best_j)
            else:
                trk.misses += 1
        for j in unmatched:
            self.tracks.append(Track(boxes[j]))
        self.tracks = [t for t in self.tracks if t.misses <= MAX_MISSES]
        # Count confirmed tracks that were seen recently. Requiring misses == 0
        # dropped people on any single missed detection and undercounted.
        return [t for t in self.tracks if t.confirmed and t.misses <= MAX_COUNT_MISSES]


class AlertState:
    def __init__(self, fps):
        self.window = deque(maxlen=COUNT_WINDOW)
        self.alert_on = False
        self.over = 0
        self.under = 0
        self.need = int(ALERT_SECONDS * fps)

    def update(self, raw):
        self.window.append(raw)
        smoothed = int(np.median(self.window))
        if not self.alert_on:
            self.over = self.over + 1 if smoothed >= CAPACITY else 0
            if self.over >= self.need:
                self.alert_on = True
        else:
            self.under = self.under + 1 if smoothed < CAPACITY - 1 else 0
            if self.under >= self.need:
                self.alert_on = False
        return smoothed


def naive_alert_toggles(raw_counts):
    """Toggles a no-smoothing alert would produce, for comparison."""
    state = [c >= CAPACITY for c in raw_counts]
    return sum(1 for a, b in zip(state, state[1:]) if a != b)


# ---- main loop -------------------------------------------------------------
def run(seconds, seed, screenshot_every, out_dir):
    rng = np.random.default_rng(seed)
    shots_dir = os.path.join(out_dir, "screenshots")
    os.makedirs(shots_dir, exist_ok=True)

    people = []
    detector = FakeDetector(rng)
    tracker = Tracker()
    alert = AlertState(FPS)

    log_f = open(os.path.join(out_dir, "edge_case_log.csv"), "w", newline="")
    log = csv.writer(log_f)
    log.writerow(["frame", "time_s", "event", "detail"])
    timeline_f = open(os.path.join(out_dir, "timeline.csv"), "w", newline="")
    timeline = csv.writer(timeline_f)
    timeline.writerow(["frame", "time_s", "ground_truth", "raw_count",
                       "smoothed_count", "alert_on"])

    total_frames = int(seconds * FPS)
    raw_counts, smoothed_counts, gts = [], [], []
    alert_history = []
    prev_raw = 0
    loop_times = []
    shots_saved = 0

    for f in range(total_frames):
        t = f / FPS
        # adjust population to schedule (people enter/leave gradually)
        target = ground_truth_target(t)
        if len(people) < target:
            people.append(Person(rng))
        elif len(people) > target:
            people.pop(rng.integers(len(people)))
        for p in people:
            p.step()

        gt_boxes = [p.box() for p in people]
        t0 = time.perf_counter()

        dets, event = detector.detect(gt_boxes)
        if event:
            log.writerow([f, round(t, 2), event, "no detections this frame"])
        boxes = [d[0] for d in dets]
        scores = [d[1] for d in dets]

        if scores and any(CONF_THRESH < s < CONF_THRESH + 0.05 for s in scores):
            log.writerow([f, round(t, 2), "borderline_confidence",
                          f"min={min(scores):.2f}"])

        confirmed = tracker.step([b for b, s in zip(boxes, scores)
                                  if s >= CONF_THRESH])
        raw = len(confirmed)
        if abs(raw - prev_raw) >= 3:
            log.writerow([f, round(t, 2), "count_jump", f"{prev_raw}->{raw}"])
        prev_raw = raw

        smoothed = alert.update(raw)
        loop_times.append(time.perf_counter() - t0)

        raw_counts.append(raw)
        smoothed_counts.append(smoothed)
        gts.append(len(people))
        alert_history.append(int(alert.alert_on))
        timeline.writerow([f, round(t, 2), len(people), raw, smoothed,
                           int(alert.alert_on)])

        # annotated frame for screenshots
        if screenshot_every and f % screenshot_every == 0:
            canvas = np.full((H, W, 3), 30, np.uint8)
            cv2.rectangle(canvas, (0, 0), (W - 1, H - 1), (80, 80, 80), 1)
            for p in people:  # ground truth in grey
                b = p.box().astype(int)
                cv2.rectangle(canvas, (b[0], b[1]), (b[2], b[3]), (90, 90, 90), 1)
            for trk in confirmed:  # tracked boxes in green with IDs
                x1, y1, x2, y2 = trk.box.astype(int)
                cv2.rectangle(canvas, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(canvas, f"ID {trk.id}", (x1, y1 - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)
            color = (0, 0, 255) if alert.alert_on else (255, 255, 255)
            cv2.putText(canvas, f"t={t:5.1f}s  GT={len(people)}  raw={raw}  "
                        f"smoothed={smoothed}/{CAPACITY}", (10, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            if alert.alert_on:
                cv2.putText(canvas, "OVER CAPACITY", (10, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 3)
            name = f"frame_{f:05d}_t{int(t):03d}s.png"
            cv2.imwrite(os.path.join(shots_dir, name), canvas)
            shots_saved += 1

    log_f.close()
    timeline_f.close()

    gt_arr = np.array(gts)
    sm_arr = np.array(smoothed_counts)
    raw_arr = np.array(raw_counts)
    lt = np.array(loop_times)
    metrics = {
        "simulated_seconds": seconds,
        "seed": seed,
        "frames": total_frames,
        "mean_abs_count_error_raw": round(float(np.mean(np.abs(raw_arr - gt_arr))), 2),
        "mean_abs_count_error_smoothed": round(float(np.mean(np.abs(sm_arr - gt_arr))), 2),
        "alert_toggles_naive": naive_alert_toggles(raw_counts),
        "alert_toggles_smoothed": sum(1 for a, b in zip(alert_history, alert_history[1:]) if a != b),
        "logic_fps_mean": round(float(1 / lt.mean()), 1),
        "logic_p95_ms": round(float(np.percentile(lt, 95) * 1000), 3),
        "screenshots_saved": shots_saved,
        "note": "Simulated detector. Measures tracking/alert logic only, not model accuracy or real camera FPS.",
    }
    with open(os.path.join(out_dir, "metrics.json"), "w") as fh:
        json.dump(metrics, fh, indent=2)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--screenshot-every", type=int, default=75,
                    help="save an annotated frame every N frames (0 = none)")
    ap.add_argument("--out", default="sim_output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    m = run(args.seconds, args.seed, args.screenshot_every, args.out)
    print(json.dumps(m, indent=2))
    print(f"\nOutputs written to ./{args.out}/")
