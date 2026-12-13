# Report Fill Sheet

Simulation run: `python simulate.py --seconds 60 --seed 42 --out sim_output`

| Field | Value | Source file or command | Status |
|---|---|---|---|
| frames | 900 | `sim_output/metrics.json` (`frames`) | MEASURED-SIM |
| mean_abs_count_error_raw | 0.11 | `sim_output/metrics.json` (`mean_abs_count_error_raw`) | MEASURED-SIM |
| mean_abs_count_error_smoothed | 0.19 | `sim_output/metrics.json` (`mean_abs_count_error_smoothed`) | MEASURED-SIM |
| alert_toggles_naive | 3 | `sim_output/metrics.json` (`alert_toggles_naive`) | MEASURED-SIM |
| alert_toggles_smoothed | 1 | `sim_output/metrics.json` (`alert_toggles_smoothed`) | MEASURED-SIM |
| logic_fps_mean | 5025.0 FPS; this run only, varies by machine | `sim_output/metrics.json` (`logic_fps_mean`) | MEASURED-SIM |
| logic_p95_ms | 0.342 ms; this run only, varies by machine | `sim_output/metrics.json` (`logic_p95_ms`) | MEASURED-SIM |
| screenshots_saved | 12 | `sim_output/metrics.json` (`screenshots_saved`) | MEASURED-SIM |
| Edge-case rows: borderline_confidence | 443 | `sim_output/edge_case_log.csv`; counted data rows by `event`, excluding header | MEASURED-SIM |
| Edge-case rows: detector_dropout | 18 | `sim_output/edge_case_log.csv`; counted data rows by `event`, excluding header | MEASURED-SIM |
| Edge-case rows: count_jump | 1 | `sim_output/edge_case_log.csv`; counted data rows by `event`, excluding header | MEASURED-SIM |
| Verification result | PASS; 9 checks passed | `python verify_simulation.py` | MEASURED-SIM |
| Department / Course | USER INPUT | Student/course records | USER INPUT |
| Submission date | USER INPUT | Student submission details | USER INPUT |
| RAM, exact Ryzen 7 model and core count, Windows version | USER INPUT | `wmic cpu get name`; `winver`; Task Manager > Performance > Memory | USER INPUT |
| Python version | Python 3.12.10 in the simulation venv; confirm the environment used for the report | `venv\Scripts\python.exe --version` | USER INPUT |
| ONNX Runtime version | Not installed in this venv; version unavailable | `venv\Scripts\python.exe -m pip show onnxruntime` returned `Package(s) not found` | NEEDS REAL RUN |
| Abstract (120 to 150 words) | USER INPUT; write after real results exist | Real results and report context | USER INPUT |
| Domain dataset description (clips, sessions, days, lighting, crowd conditions) | USER INPUT | Dataset records / collection notes | USER INPUT |
| Total images; train/val/test split by session; near-duplicates removed; annotation tool; annotator count; agreement check | NEEDS REAL RUN; dataset is not present | Dataset inventory and annotation/duplicate audit; no dataset or audit script is present in this workspace | NEEDS REAL RUN |
| Epochs run and best epoch | NEEDS REAL RUN | `python train.py` (`train.py` is not present in this workspace) | NEEDS REAL RUN |
| Training hardware and training time | NEEDS REAL RUN | `python train.py` (`train.py` is not present in this workspace) | NEEDS REAL RUN |
| FP32 and INT8 test mAP50-95; mAP drop; model size; p50 and p95 latency; inference FPS | NEEDS REAL RUN | `python export.py`; `python quantize.py`; `python benchmark.py` (these scripts are not present in this workspace) | NEEDS REAL RUN |
| Benchmark thread count and power settings | USER INPUT; include plugged-in state and Lenovo Vantage performance mode if used | Benchmark setup notes; Task Manager / Lenovo Vantage | USER INPUT |
| FP32 and INT8 end-to-end mean FPS, min FPS, p95 frame time, and pass/fail against 15 FPS | NEEDS REAL RUN; requires a test clip of at least 60 seconds | `python pipeline.py` for each model mode on a >=60-second test clip; `pipeline.py` is not present and its CLI options cannot be verified here | NEEDS REAL RUN |
| Input-size, stride, or thread changes needed to reach 15 FPS | USER INPUT, based on the real benchmark | Real benchmark configuration and results | USER INPUT |
| Edge-case failure analysis (two most common failures, snapshots, causes, fixes) | USER INPUT, from the real `edge_case_log.csv`; current simulation events are not real-camera failures | Real pipeline `edge_case_log.csv` and snapshots | USER INPUT |
| Requirements check table (Pass/Fail for each row) | NEEDS REAL RUN against real pipeline/model results | No real-pipeline requirements check command/script is present; `python verify_simulation.py` verifies only the simulation | NEEDS REAL RUN |
| Figure 3 caption and simulation discussion sentences | USER INPUT | Figure 3 and measured simulation results | USER INPUT |
| What worked discussion | USER INPUT | Real results and project observations | USER INPUT |
| Conclusion (3 or 4 sentences) | USER INPUT; write after results exist | Real results and report context | USER INPUT |

This simulation uses a simulated detector and measures tracking/alert logic only. It does not test a real detector, camera FPS, or dataset.

## Blocked until real run

- ONNX Runtime version: install/use the intended inference environment, then run `python -m pip show onnxruntime`. It is not installed in the simulation venv.
- Dataset image/split/duplicate/annotation/agreement fields: dataset and audit tooling are absent, so no exact command is available from this workspace; run the project's dataset audit once supplied.
- Epochs, best epoch, training hardware, and training time: run `python train.py`; the script is absent here.
- FP32/INT8 accuracy, model size, latency, and inference FPS: run `python export.py`, `python quantize.py`, and `python benchmark.py`; these scripts are absent here.
- FP32/INT8 end-to-end FPS and 15 FPS pass/fail: run `python pipeline.py` in each mode using a test clip of at least 60 seconds. The script and its CLI options are absent, so no more specific command can be stated without guessing.
- Real-pipeline requirements check table: no check command/script is supplied in this workspace. The available `python verify_simulation.py` is not a real-pipeline requirements check.

## Simulation verification

```text
PASS  frames: expected 900, got 900
PASS  mean_abs_count_error_raw: expected 0.11, got 0.11
PASS  mean_abs_count_error_smoothed: expected 0.19, got 0.19
PASS  alert_toggles_naive: expected 3, got 3
PASS  alert_toggles_smoothed: expected 1, got 1
PASS  screenshots_saved: expected 12, got 12
PASS  event borderline_confidence: expected 443, got 443
PASS  event detector_dropout: expected 18, got 18
PASS  event count_jump: expected 1, got 1

Outputs written to: C:\Users\CHINMA~1\AppData\Local\Temp\sim_verify_1klewgyg
All checks passed.
```