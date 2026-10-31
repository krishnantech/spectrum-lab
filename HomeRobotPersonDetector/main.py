"""
main.py — Pip entry point.

Wires together all implementations and starts the tracking pipeline.

Default stack (zero dependencies beyond opencv-python + numpy):
    Source:     SyntheticSource   blank frames paired with MockDetector
    Detector:   MockDetector      synthetic sine-wave detections
    Tracker:    MockTracker       IoU-based, no install needed
    Re-ID:      MockReIDModel     synthetic embeddings, no install needed
    Controller: PrintController   logs motor commands to stdout
    Beacon:     MockBeaconReader  synthetic RSSI

Real stack (requires: pip install ultralytics torchreid gdown tensorboard):
    Detector:   YoloV8Detector      real YOLOv8n person detection
    Tracker:    ByteTrackTracker    real ByteTrack multi-object tracking
    Re-ID:      OSNetReIDModel      real OSNet person Re-ID

Usage examples:

    # Basic mock run
    python main.py

    # Target disappears after 10s — watch recovery states
    python main.py --disappear 10

    # Two synthetic people — tests Re-ID discrimination
    python main.py --bystander

    # Target disappears, no beacon — goes straight to LOST_IDLE
    python main.py --disappear 10 --no-beacon

    # Real webcam, real detector + tracker, mock Re-ID
    python main.py --source webcam --detector yolo --tracker bytetrack

    # Full real stack
    python main.py --source webcam --detector yolo --tracker bytetrack --reid osnet

    # Video file, full real stack
    python main.py --source file --video /path/to/test.mp4 --detector yolo --tracker bytetrack --reid osnet

    # Print every cycle
    python main.py --log-every 1
"""

import argparse
import os
import platform
import sys
import traceback

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))

from interfaces import ImageSource
from implementations import (
    WebcamSource,
    VideoFileSource,
    MockDetector,
    MockTracker,
    MockReIDModel,
    PrintController,
    MockBeaconReader,
)
from core import TrackingPipeline, PipelineConfig


# ── SyntheticSource ───────────────────────────────────────────────────────────

class SyntheticSource(ImageSource):
    """
    ImageSource producing blank black frames.
    Paired with MockDetector, which generates synthetic detections
    independently of frame content. Zero-dependency testing.
    """

    def __init__(self, width: int = 1280, height: int = 720, fps: float = 10.0):
        self._width  = width
        self._height = height
        self._fps    = fps

    def read(self) -> np.ndarray:
        return np.zeros((self._height, self._width, 3), dtype=np.uint8)

    def release(self) -> None:
        pass

    @property
    def frame_width(self) -> int:
        return self._width

    @property
    def frame_height(self) -> int:
        return self._height

    @property
    def fps(self) -> float:
        return self._fps


# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Pip — child tracking pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--source", choices=["mock", "webcam", "picam", "file"], default="mock",
        help="Image source (default: mock). "
             "picam = CSI camera via picamera2 (Raspberry Pi only)."
    )
    p.add_argument(
        "--video", type=str, default=None,
        help="Path to video file (required when --source=file)"
    )
    p.add_argument(
        "--device", type=int, default=0,
        help="Webcam device index (default: 0)"
    )
    p.add_argument(
        "--detector", choices=["mock", "yolo"], default="mock",
        help="Detector implementation (default: mock). "
             "yolo requires: pip install ultralytics"
    )
    p.add_argument(
        "--tracker", choices=["mock", "bytetrack"], default="mock",
        help="Tracker implementation (default: mock). "
             "bytetrack requires: pip install ultralytics"
    )
    p.add_argument(
        "--reid", choices=["mock", "osnet"], default="mock",
        help="Re-ID implementation (default: mock). "
             "osnet requires: pip install torchreid gdown tensorboard"
    )
    p.add_argument(
        "--controller", choices=["print", "romi"], default="print",
        help="Motor controller (default: print). "
             "romi requires: pip install smbus2 and a Romi 32u4 over I2C."
    )
    p.add_argument(
        "--romi-bus", type=int, default=1,
        help="I2C bus number for --controller romi (default: 1)"
    )
    p.add_argument(
        "--romi-addr", type=lambda x: int(x, 0), default=0x14,
        help="Romi 32u4 I2C address (default: 0x14)"
    )
    p.add_argument(
        "--romi-max-speed", type=float, default=0.45,
        help="Romi wheel speed in m/s at full PWM (default: 0.45)"
    )
    p.add_argument(
        "--fps", type=float, default=10.0,
        help="Pipeline cycle rate in fps (default: 10)"
    )
    p.add_argument(
        "--bystander", action="store_true",
        help="Add a second synthetic person (mock detector only)"
    )
    p.add_argument(
        "--disappear", type=float, default=None, metavar="SECONDS",
        help="Target disappears after N seconds (mock detector only)"
    )
    p.add_argument(
        "--no-beacon", action="store_true",
        help="Disable mock beacon — recovery skips BLE_HUNT, goes to LOST_IDLE"
    )
    p.add_argument(
        "--log-every", type=int, default=10,
        help="Print status line every N cycles (default: 10, 0=never)"
    )
    p.add_argument(
        "--profile", action="store_true",
        help="Print per-stage timing (detect/track/reid) every cycle"
    )
    p.add_argument(
        "--cycle-stride", type=int, default=1, metavar="N",
        help="Do real work every N ticks (default: 1). Source still drains "
             "every tick so streams stay time-current; only detect/track/reid/"
             "motor/recovery are skipped. Effective work rate = fps / N."
    )
    p.add_argument(
        "--gui", action="store_true",
        help="Start Flask monitoring GUI (live video + status panel)"
    )
    p.add_argument(
        "--host", type=str, default="0.0.0.0",
        help="Flask bind address (default: 0.0.0.0 — reachable on LAN)"
    )
    p.add_argument(
        "--port", type=int, default=5000,
        help="Flask port (default: 5000)"
    )
    return p.parse_args()


# ── Model path ───────────────────────────────────────────────────────────────

def _default_model_path() -> str:
    if platform.machine() == "aarch64":          # Raspberry Pi
        if os.path.exists("yolov8n_ncnn_model"):
            return "yolov8n_ncnn_model"
    elif platform.system() == "Windows":
        if os.path.exists("yolov8n_openvino_model"):
            return "yolov8n_openvino_model"
    return "yolov8n.pt"                          # fallback — auto-downloads


# ── Builder helpers ───────────────────────────────────────────────────────────

def _build_source(args: argparse.Namespace) -> ImageSource:
    if args.source == "mock":
        print("[MAIN] Source:    SyntheticSource (blank frames)")
        return SyntheticSource(fps=args.fps)

    if args.source == "webcam":
        source = WebcamSource(device_index=args.device)
        print(f"[MAIN] Source:    WebcamSource "
              f"(device={args.device}  "
              f"{source.frame_width}x{source.frame_height} @ {source.fps:.0f}fps)")
        return source

    if args.source == "picam":
        try:
            from implementations.picamera_source import PiCameraSource
            source = PiCameraSource(camera_num=args.device)
            print(f"[MAIN] Source:    PiCameraSource "
                  f"(camera_num={args.device}  "
                  f"{source.frame_width}x{source.frame_height} @ {source.fps:.0f}fps)")
            return source
        except ImportError:
            print("ERROR: PiCameraSource requires picamera2 (Raspberry Pi only).\n"
                  "       Install with: sudo apt install -y python3-picamera2 "
                  "python3-libcamera python3-kms++\n"
                  "       And recreate the venv with --system-site-packages.\n"
                  "       On non-Pi hardware, use --source webcam or --source file.")
            sys.exit(1)

    # file
    if not args.video:
        print("ERROR: --source=file requires --video <path>")
        sys.exit(1)
    source = VideoFileSource(path=args.video, loop=False)
    print(f"[MAIN] Source:    VideoFileSource ({args.video}  "
          f"{source.frame_width}x{source.frame_height} @ {source.fps:.0f}fps)")
    return source


def _build_detector(args: argparse.Namespace, source: ImageSource):
    if args.detector == "yolo":
        try:
            import torch
            from implementations.yolov8_detector import YoloV8Detector
            device = "cuda" if torch.cuda.is_available() else "cpu"
            model_path = _default_model_path()
            detector = YoloV8Detector(model_path=model_path, device=device)
            print(f"[MAIN] Detector:  YoloV8Detector ({model_path})  device={device}")
            return detector
        except ImportError as e:
            traceback.print_exc()
            print(f"\nERROR: YoloV8Detector failed to load: {e}\n"
                  "       Common causes:\n"
                  "         - ultralytics not installed:  pip install ultralytics\n"
                  "         - torch broken (numpy ABI mismatch after reinstall)\n"
                  "         - NCNN model dir present but `ncnn` package missing:\n"
                  "             pip install ncnn   OR   rm -rf yolov8n_ncnn_model\n"
                  "       Or omit --detector to use MockDetector.")
            sys.exit(1)

    detector = MockDetector(
        frame_width=source.frame_width,
        frame_height=source.frame_height,
        include_bystander=args.bystander,
        disappear_at_seconds=args.disappear,
    )
    note = ""
    if args.bystander: note += " +bystander"
    if args.disappear: note += f" (disappears at {args.disappear}s)"
    print(f"[MAIN] Detector:  MockDetector{note} (synthetic, not real video)")
    return detector


def _build_tracker(args: argparse.Namespace, detector):
    if args.tracker == "bytetrack":
        try:
            from implementations.bytetrack_tracker import ByteTrackTracker
            tracker = ByteTrackTracker(detector=detector, frame_rate=int(args.fps))
            print("[MAIN] Tracker:   ByteTrackTracker")
            return tracker
        except ImportError:
            print("ERROR: ByteTrackTracker requires ultralytics.\n"
                  "       Install with: pip install ultralytics\n"
                  "       Or omit --tracker to use MockTracker.")
            sys.exit(1)

    tracker = MockTracker()
    print("[MAIN] Tracker:   MockTracker (IoU-based)")
    return tracker


def _build_controller(args: argparse.Namespace):
    if args.controller == "romi":
        try:
            from implementations.romi_controller import RomiController
            controller = RomiController(
                bus_num=args.romi_bus,
                address=args.romi_addr,
                max_wheel_mps=args.romi_max_speed,
            )
            print(f"[MAIN] Controller: RomiController "
                  f"(i2c-{args.romi_bus} @ 0x{args.romi_addr:02x})")
            return controller
        except ImportError:
            print("ERROR: RomiController requires smbus2.\n"
                  "       Install with: pip install smbus2\n"
                  "       Or omit --controller to use PrintController.")
            sys.exit(1)
        except (FileNotFoundError, PermissionError, OSError) as e:
            print(f"ERROR: Could not open I2C bus {args.romi_bus}: {e}\n"
                  "       Enable I2C (sudo raspi-config -> Interface Options).\n"
                  "       Verify the Romi is connected: sudo i2cdetect -y 1")
            sys.exit(1)

    controller = PrintController(log_every_n=args.log_every)
    print("[MAIN] Controller: PrintController "
          "(swap for RomiController with --controller romi)")
    return controller


def _build_reid(args: argparse.Namespace):
    if args.reid == "osnet":
        try:
            from implementations.osnet_reid import OSNetReIDModel
            reid = OSNetReIDModel()
            print("[MAIN] Re-ID:     OSNetReIDModel (osnet_x0_25)")
            return reid
        except ImportError:
            print("ERROR: OSNetReIDModel requires torchreid.\n"
                  "       Install with: pip install torchreid gdown tensorboard\n"
                  "       Or omit --reid to use MockReIDModel.")
            sys.exit(1)

    reid = MockReIDModel()
    print("[MAIN] Re-ID:     MockReIDModel (synthetic embeddings)")
    return reid


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    args = parse_args()

    if args.source == "picam":
        try:
            # Side-effect import — load torch's bundled OpenBLAS before picamera2's
            # transitive deps dlopen the system one. libtorch_cpu.so has an
            # unresolved external reference to `sbgemm_` (Single-precision Bfloat16
            # GEMM — bf16 matrix-multiply, added to OpenBLAS around 0.3.26). torch's
            # aarch64 wheel ships that symbol in its bundled torch/lib/libopenblas;
            # Pi OS Bookworm's system libopenblas.so.0 is 0.3.21 and does not export
            # it. ld.so resolves each symbol against the first shared object that
            # defines it among the libraries loaded into the process — so whichever
            # libopenblas lands in the address space first "wins" for the entire run.
            # Picamera2's libcamera/kms stack pulls in the system libopenblas during
            # its import; if that happens before torch loads, torch's own libopenblas
            # is already shadowed and the `sbgemm_` lookup fails. Importing torch
            # first binds the symbol table to torch's bundled version up front.
            import torch  # noqa: F401
        except ImportError:
            pass  # fine on dev boxes without torch; _build_* reports if actually needed

    source     = _build_source(args)
    detector   = _build_detector(args, source)
    tracker    = _build_tracker(args, detector)
    reid       = _build_reid(args)
    controller = _build_controller(args)
    beacon     = MockBeaconReader(available=not args.no_beacon)

    print(f"[MAIN] Beacon:    MockBeaconReader "
          f"({'disabled' if args.no_beacon else 'synthetic RSSI'})")

    config = PipelineConfig(
        target_fps=args.fps,
        log_every_n_cycles=args.log_every,
        profile=args.profile,
        cycle_stride=args.cycle_stride,
    )
    print(f"[MAIN] Cycle rate: {args.fps} fps  |  "
          f"Lost grace: {config.lost_grace_cycles} cycles "
          f"({config.lost_grace_cycles / args.fps:.1f}s)\n")

    on_cycle = None
    if args.gui:
        from implementations.flask_visualizer import FlaskVisualizer
        viz = FlaskVisualizer(host=args.host, port=args.port)
        viz.start()
        on_cycle = viz.on_cycle

    TrackingPipeline(
        source=source,
        detector=detector,
        tracker=tracker,
        reid=reid,
        controller=controller,
        beacon=beacon,
        config=config,
        on_cycle=on_cycle,
    ).run()


if __name__ == "__main__":
    main()
