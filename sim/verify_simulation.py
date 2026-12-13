"""
Runs simulate.py and checks the results against the expected values
recorded in sample_report.md (seed 42, 60 seconds).

Exit code 0 = all checks passed, 1 = at least one check failed.
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))

# Expected values for: python simulate.py --seconds 60 --seed 42
EXPECTED = {
    "frames": 900,
    "mean_abs_count_error_raw": 0.11,
    "mean_abs_count_error_smoothed": 0.19,
    "alert_toggles_naive": 3,
    "alert_toggles_smoothed": 1,
    "screenshots_saved": 12,
}
# Edge-case event counts (excluding the CSV header)
EXPECTED_EVENTS = {
    "borderline_confidence": 443,
    "detector_dropout": 18,
    "count_jump": 1,
}
TOLERANCE = 0.005  # for the floating-point error metrics


def main():
    out_dir = tempfile.mkdtemp(prefix="sim_verify_")
    cmd = [sys.executable, os.path.join(HERE, "simulate.py"),
           "--seconds", "60", "--seed", "42", "--out", out_dir]
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
    if result.returncode != 0:
        print("FAIL: simulate.py exited with an error")
        print(result.stderr)
        return 1

    with open(os.path.join(out_dir, "metrics.json")) as fh:
        metrics = json.load(fh)

    failures = []
    for key, expected in EXPECTED.items():
        got = metrics.get(key)
        if isinstance(expected, float):
            ok = got is not None and abs(got - expected) <= TOLERANCE
        else:
            ok = got == expected
        status = "PASS" if ok else "FAIL"
        print(f"{status}  {key}: expected {expected}, got {got}")
        if not ok:
            failures.append(key)

    with open(os.path.join(out_dir, "edge_case_log.csv")) as fh:
        rows = list(csv.reader(fh))[1:]  # skip header
    events = Counter(r[2] for r in rows if len(r) >= 3)
    for key, expected in EXPECTED_EVENTS.items():
        got = events.get(key, 0)
        ok = got == expected
        print(f"{'PASS' if ok else 'FAIL'}  event {key}: expected {expected}, got {got}")
        if not ok:
            failures.append(key)

    print(f"\nOutputs written to: {out_dir}")
    if failures:
        print(f"{len(failures)} check(s) failed: {', '.join(failures)}")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
