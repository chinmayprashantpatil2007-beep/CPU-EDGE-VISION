# CPU-Edge-Vision

A real-time occupancy tracker designed to run on a laptop CPU. It detects people in video, tracks them across frames, smooths the count to prevent flickering alerts, and logs edge-case failures.

> **Status: simulation only.** The tracking, smoothing, alert, and logging logic is implemented and verified on synthetic data. The detector, dataset, INT8 quantization, and real-camera FPS are planned and have not yet been run. No accuracy or real-world speed claims are made in this repository.

## What Is Implemented

| Component | File | Status |
|---|---|---|
| Synthetic room, simulated detector, tracking, smoothing, hysteresis alerts, and edge-case logging | `sim/simulate.py` | Implemented and verified |
| Verification of simulation results against expected values | `sim/verify_simulation.py` | Implemented and passing |
| Training the YOLOv8n person detector | `train.py` | Planned, not in this repo yet |
| FP32 ONNX export | `export.py` | Planned, not in this repo yet |
| INT8 static quantization | `quantize.py` | Planned, not in this repo yet |
| Model-level latency benchmark | `benchmark.py` | Planned, not in this repo yet |
| Real-time pipeline on webcam or video | `pipeline.py` | Planned, not in this repo yet |

## Requirements

- Python 3.9 or newer (tested with Python 3.12)
- Windows, macOS, or Linux (tested on Windows 11)

## Quick Start

Run these commands from the repository root:

```bash
cd sim
python -m venv venv
```

Activate the environment and install requirements:

```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

```bash
# macOS / Linux
source venv/bin/activate
python -m pip install -r requirements.txt
```

## Run the Simulation

From the `sim/` directory, run:

```bash
python simulate.py --seconds 60 --seed 42
```

Outputs are written to `sim_output/`:

| File | Contents |
|---|---|
| `sim_output/screenshots/` | Annotated frames: grey = ground truth, green = tracked people with IDs, red text = alert active |
| `sim_output/metrics.json` | Summary metrics |
| `sim_output/edge_case_log.csv` | Detector dropouts, borderline confidence scores, and count jumps |
| `sim_output/timeline.csv` | Per-frame ground truth, raw count, smoothed count, and alert state |

## Verify the Results

From the `sim/` directory, run:

```bash
python verify_simulation.py
```

The script runs the simulation and checks 9 values for seed 42:

- Frames: 900
- Mean count error: raw 0.11, smoothed 0.19
- Alert toggles: naive 3, smoothed 1
- Screenshots saved: 12
- Edge-case events: 443 borderline confidence, 18 detector dropouts, 1 count jump

The script exits with code 0 when all checks pass.

## What the Simulation Tests

- **Tracking:** IoU matching assigns persistent IDs. A track is confirmed after 3 hits.
- **Counting:** A person is counted if their track was seen within the last 3 frames. Requiring a track to be seen on the current frame undercounted people whenever the detector missed one. This bug was found during testing and fixed.
- **Smoothing:** Box positions are smoothed with an exponential moving average. The displayed count is the median of the last 15 frames.
- **Alerts:** The alert turns on when the smoothed count is at or above capacity (10) for 10 seconds, and turns off only when it stays below 9 for 10 seconds. The gap between these thresholds (hysteresis) prevents toggling when the count hovers near capacity.

## What the Simulation Does Not Test

- Real detector accuracy or errors
- Real camera or video input
- Real CPU frame rate
- INT8 quantization accuracy or speed
- Lighting, occlusion, or camera-angle effects

## Planned Work

1. Record a dataset of the target room across several sessions, and split by session to prevent leakage.
2. Fine-tune YOLOv8n on the dataset.
3. Export to ONNX and quantize to INT8.
4. Benchmark FP32 against INT8 on a CPU.
5. Run the full pipeline on recorded video and measure end-to-end FPS against the 15 FPS target.

Results from these steps will be added here when they are complete.