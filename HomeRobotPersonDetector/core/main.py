"""
main.py — ChildGuard Rover entry point.

Wires together all implementations and starts the tracking pipeline.

Usage:
    # Full mock run (no hardware, no models needed)
    python main.py

    # With real webcam, still using mock tracker/reid
    python main.py --source webcam

    # Full real stack (requires ultralytics + torchreid installed)
    python main.py --source webcam --tracker bytetrack --reid osnet

    # Test recovery behavior — target disappears after 10 seconds
    python main.py --disappear 10

Run `python main.py --help` for all options.
"""

import argparse
import sys
import os

from interfaces import ImageSource

# Make project root importable regardless of working directory
sys.path.insert(0, os.path.dirname(__file__))

from implementations import (
    WebcamSource,
    VideoFileSource,
    MockDetector,
    ByteTrackTracker,
    OSNetReIDModel,
    PrintController,
    MockBeaconReader,
)
from core import TrackingPipeline, PipelineConfig


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="ChildGuard Rover — child tracking pipeline"
    )
    p.add_argument(
        "--source", choices=["mock", "webcam", "file"], default="mock",
        help="Image source. mock=synthetic frames, webcam=USB camera, file=video file"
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
        "--tracker", choices=["mock", "bytetrack"], default="mock",
        help="Tracker implementation (bytetrack requires: pip install ultralytics)"
    )
    p.add_argument(
        "--reid", choices=["mock", "osnet"], default="mock",
        help="Re-ID implementation (osnet requires: pip install torchreid)"
    )
    p.add_argument(
        "--fps", type=float, default=10.0,
        help="Pipeline cycle rate in frames per second (default: 10)"
    )
    p.add_argument(
        "--bystander", action="store_true",
        help="Add a second synthetic person (tests Re-ID discrimination)"
    )
    p.add_argument(
        "--disappear", type=float, default=None, metavar="SECONDS",
        help="MockDetector only: target disappears after N seconds (tests recovery)"
    )
    p.add_argument(
        "--no-beacon", action="store_true",
        help="Simulate no BLE beacon worn (tests recovery without BLE_HUNT)"
    )
    p.add_argument(
        "--log-every", type=int, default=10,
        help="Print a status line every N cycles (default: 10, 0=never)"
    )
    return p.parse_args()


def build_source(args: argparse.Namespace):
    if args.source == "mock":
        return MockDetector(
            include_bystander=args.bystander,
            disappear_at_seconds=args.disappear,
        ), None  # MockDetector acts as source+detector combined below
    if args.source == "webcam":
        return WebcamSource(device_index=args.device), None
    if args.source == "file":
        if not args.video:
            print("ERROR: --source=file requires --video <path>")
            sys.exit(1)
        return VideoFileSource(path=args.video, loop=False), None
    raise ValueError(f"Unknown source: {args.source}")


def main() -> None:
    args = parse_args()

    # ── Image source ──────────────────────────────────────────────────────────
    if args.source == "mock":
        # MockDetector generates synthetic frames internally — we use a
        # small blank numpy frame as the ImageSource stand-in.
        import numpy as np

        class _SyntheticSource(ImageSource):
            """Minimal ImageSource that produces blank frames for MockDetector."""
            def read(self):
                return np.zeros((720, 1280, 3), dtype=np.uint8)
            def release(self): pass
            @property
            def frame_width(self) -> int:
                return 1280
            @property
            def frame_height(self) -> int:
                return 720
            @property
            def fps(self) -> float:
                return args.fps

        source   = _SyntheticSource()
        detector = MockDetector(
            frame_width=1280,
            frame_height=720,
            include_bystander=args.bystander,
            disappear_at_seconds=args.disappear,
        )
    elif args.source == "webcam":
        source   = WebcamSource(device_index=args.device)
        detector = _build_detector()
    else:  # file
        if not args.video:
            print("ERROR: --source=file requires --video <path>")
            sys.exit(1)
        source   = VideoFileSource(path=args.video, loop=False)
        detector = _build_detector()

    # ── Tracker ───────────────────────────────────────────────────────────────
    if args.tracker == "bytetrack":
        from implementations.bytetrack_tracker import ByteTrackTracker
        tracker = ByteTrackTracker()
        print("[MAIN] Tracker: ByteTrack")
    else:
        print("ERROR: --tracker must be 'bytetrack'")
        sys.exit(1)

    # ── Re-ID model ───────────────────────────────────────────────────────────
    if args.reid == "osnet":
        from implementations.osnet_reid import OSNetReIDModel
        reid = OSNetReIDModel()
        print("[MAIN] Re-ID: OSNet x0.25")
    else:
        print("ERROR: --reid must be 'osnet'")
        sys.exit(1)

    # ── Motor controller ──────────────────────────────────────────────────────
    # PrintController: logs commands. Swap for PwmController when motors arrive.
    controller = PrintController(log_every_n=args.log_every)
    print("[MAIN] Controller: PrintController (no hardware)")

    # ── Beacon ────────────────────────────────────────────────────────────────
    beacon = MockBeaconReader(available=not args.no_beacon)
    beacon_label = "disabled" if args.no_beacon else "mock (synthetic RSSI)"
    print(f"[MAIN] Beacon: {beacon_label}")

    # ── Pipeline config ───────────────────────────────────────────────────────
    config = PipelineConfig(
        target_fps=args.fps,
        log_every_n_cycles=args.log_every,
    )
    print(f"[MAIN] Cycle rate: {args.fps} fps  |  "
          f"Lost grace: {config.lost_grace_cycles} cycles "
          f"({config.lost_grace_cycles / args.fps:.1f}s)\n")

    # ── Wire and run ──────────────────────────────────────────────────────────
    pipeline = TrackingPipeline(
        source=source,
        detector=detector,
        tracker=tracker,
        reid=reid,
        controller=controller,
        beacon=beacon,
        config=config,
    )
    pipeline.run()


def _build_detector():
    """Real detector placeholder — returns MockDetector until YOLOv8 is added."""
    # Replace with:
    #   from implementations.yolov8_detector import YoloV8Detector
    #   return YoloV8Detector()
    print("[MAIN] Detector: Mock (swap for YoloV8Detector when ready)")
    return MockDetector()


if __name__ == "__main__":
    main()
