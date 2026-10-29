# ChildGuard Rover — Person Tracking Pipeline

A Raspberry Pi 5 robot that tracks a child using a webcam, follows them autonomously, and alerts a caregiver when the child is lost. Built for families of children with autism who may wander.

**Detection stack:** YOLOv8n → ByteTrack → OSNet Re-ID  
**Recovery states:** TRACKING → SEARCH_SPIN → SEARCH_ADVANCE → BLE_HUNT → LOST_IDLE  
**Monitoring:** Flask web GUI streamed over WiFi to any phone or laptop

---

## Requirements

- Python 3.10+
- Raspberry Pi 5 (4 GB RAM) — or any Linux/Windows machine for development
- USB webcam, or CSI camera attached to the Pi 5 CAM port (CanaKit / Pi Camera Module)

---

## Setup

### 1. Create a virtual environment

```bash
python -m venv .venv

# Linux / macOS / Pi
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

**Pi 5 with CSI camera:** create the venv with `--system-site-packages` instead,
so it can see the apt-installed `picamera2` / `libcamera` bindings
(these are not on PyPI — see "CSI camera setup" below).

```bash
python -m venv .venv --system-site-packages
source .venv/bin/activate
```

### 2. Install PyTorch manually first

PyTorch must be installed before the rest of the dependencies because `torchreid` and `ultralytics` depend on it and will pull an incompatible version if left to pip.

**Raspberry Pi 5 (ARM64):**
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

**Windows — CPU only (development/testing):**
```bash
pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cpu
```

**Windows / Linux — CUDA GPU:**
```bash
# Replace cu121 with your CUDA version (cu118, cu121, cu124, etc.)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

### 3. Install remaining dependencies

```bash
pip install -r requirements.txt
```

> **Note:** `ultralytics` is pinned to `8.4.47`. Version 8.4.51+ breaks BYTETracker on ARM64 — do not upgrade without testing on the Pi.

---

## Running

### Mock run (no camera, no GPU — zero extra dependencies)

```bash
python main.py
```

Produces synthetic detections and prints tracking state to stdout. Safe to run anywhere.

### Webcam + full real stack

```bash
python main.py --source webcam --detector yolo --tracker bytetrack --reid osnet
```

Device (CPU/CUDA) is detected automatically.

### Pi 5 CSI camera + full real stack

```bash
python main.py --source picam --detector yolo --tracker bytetrack --reid osnet
```

Requires the CSI camera setup described below. Use `--device 1` to select the
second CAM port if you have two cameras connected.

### Video file

```bash
python main.py --source file --video /path/to/clip.mp4 --detector yolo --tracker bytetrack --reid osnet
```

### With the web monitoring GUI

```bash
python main.py --source webcam --detector yolo --tracker bytetrack --reid osnet --gui
```

Open `http://<device-ip>:5000` on any browser on the same WiFi network. The page shows a live annotated video feed, recovery state, motor command direction, and cycle time.

---

## CLI reference

| Flag | Default | Description |
|------|---------|-------------|
| `--source` | `mock` | `mock` / `webcam` / `picam` / `file` |
| `--video` | — | Path to video file (`--source file` only) |
| `--device` | `0` | Webcam device index, or picam camera number |
| `--detector` | `mock` | `mock` / `yolo` |
| `--tracker` | `mock` | `mock` / `bytetrack` |
| `--reid` | `mock` | `mock` / `osnet` |
| `--fps` | `10` | Pipeline cycle rate |
| `--bystander` | off | Add a second synthetic person (mock only) |
| `--disappear` | — | Target disappears after N seconds (mock only) |
| `--no-beacon` | off | Skip BLE_HUNT recovery state |
| `--log-every` | `10` | Print status every N cycles (0 = off) |
| `--profile` | off | Print per-stage timing every 100 cycles |
| `--gui` | off | Start Flask monitoring GUI |
| `--host` | `0.0.0.0` | Flask bind address |
| `--port` | `5000` | Flask port |

---

## Architecture

All components are dependency-injected via interfaces. Swap any layer without touching the pipeline:

```
ImageSource → Detector → Tracker → ReIDModel → MotorController
                                              ↑
                                        BeaconReader
```

| Interface | Mock | Real |
|-----------|------|------|
| `ImageSource` | `SyntheticSource` (blank frames) | `WebcamSource`, `PiCameraSource`, `VideoFileSource` |
| `Detector` | `MockDetector` (sine-wave boxes) | `YoloV8Detector` (YOLOv8n) |
| `Tracker` | `MockTracker` (IoU) | `ByteTrackTracker` |
| `ReIDModel` | `MockReIDModel` (random embeddings) | `OSNetReIDModel` (osnet_x0_25) |
| `MotorController` | `PrintController` (stdout) | *(wire your own PWM driver)* |
| `BeaconReader` | `MockBeaconReader` (synthetic RSSI) | *(wire your BLE reader)* |

---

## CSI camera setup (Pi 5 CAM port)

The CanaKit / Pi Camera Module ribbon-cable camera uses `libcamera`, not V4L2.
`cv2.VideoCapture(0)` will not open it reliably — use `--source picam` instead.

The `picamera2` / `libcamera` / `kms++` Python bindings are **apt-only**
(the C++ bindings have to link against the system `libcamera.so`, so they
can't ship as generic PyPI wheels). On the Pi:

```bash
# 1. Confirm the camera is detected
rpicam-hello --list-cameras

# 2. Install the Python bindings (system-wide, apt)
sudo apt update
sudo apt install -y python3-picamera2 python3-libcamera python3-kms++

# 3. Recreate the venv so it can see the system packages
deactivate                        # if active
rm -rf .venv
python -m venv .venv --system-site-packages
source .venv/bin/activate
pip install -r requirements.txt   # torch + ultralytics etc. still go in the venv

# 4. Smoke-test the camera on its own
python -c "from picamera2 import Picamera2; Picamera2().start(); print('ok')"

# 5. Run the pipeline
python main.py --source picam --detector yolo --tracker bytetrack --reid osnet
```

---

## NCNN export (optional — faster inference on Pi)

Export the model once to NCNN format for ~2× faster inference on the Pi's ARM CPU:

```python
from ultralytics import YOLO
YOLO('yolov8n.pt').export(format='ncnn')
```

Then pass `model_path='yolov8n_ncnn_model'` to `YoloV8Detector`.
