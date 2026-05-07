"""
main.py — Pip (ChildGuard Rover) entry point.

Wires together all implementations and starts the tracking pipeline.

Default stack (zero dependencies beyond opencv-python + numpy):
    ImageSource:    MockDetector (synthetic frames)
    Detector:       MockDetector
    Tracker:        MockTracker  (IoU-based, no install needed)
    ReID:           MockReIDModel (synthetic embeddings, no install needed)
    Controller:     PrintController (logs motor commands to stdout)
    Beacon:         MockBeaconReader (synthetic RSSI)

Upgrade path (swap in real implementations as you install packages):
    --tracker bytetrack   requires: pip install ultralytics
    --reid    osnet       requires: pip install torchreid
    --source  webcam      requires: USB camera connected
    --source  file        requires: --video <path>

Usage examples:

    # Basic mock run — watch motor commands and state transitions
    python main.py

    # Target disappears after 10s — watch recovery states
    python main.py --disappear 10

    # Two people — tests Re-ID discrimination
    python main.py --bystander

    # Target disappears, no beacon — skips BLE_HUNT, goes straight to LOST_IDLE
    python main.py --disappear 10 --no-beacon

    # Print every cycle instead of every 10
    python main.py --log-every 1

    # Real webcam, still mock tracker + reid
    python main.py --source webcam

    # Full real stack (requires ultralytics + torchreid installed)
    python main.py --source webcam --tracker bytetrack --reid osnet

    # Video file as input
    python main.py --source file --video /path/to/test.mp4

Run python main.py --help for all options.
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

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


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Pip — child tracking pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--source", choices=["mock", "webcam", "file"], default="mock",
        help="Image source (default: mock)"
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
        help="Tracker implementation (default: mock). "
             "bytetrack requires: pip install ultralytics"
    )
    p.add_argument(
        "--reid", choices=["mock", "osnet"], default="mock",
        help="Re-ID implementation (default: mock). "
             "osnet requires: pip install torchreid"
    )
    p.add_argument(
        "--fps", type=float, default=10.0,
        help="Pipeline cycle rate in fps (default: 10)"
    )
    p.add_argument(
        "--bystander", action="store_true",
        help="Add a second synthetic person to test Re-ID discrimination "
             "(mock source only)"
    )
    p.add_argument(
        "--disappear", type=float, default=None, metavar="SECONDS",
        help="Target disappears after N seconds — triggers recovery states "
             "(mock source only)"
    )
    p.add_argument(
        "--no-beacon", action="store_true",
        help="Disable mock beacon — recovery skips BLE_HUNT, goes to LOST_IDLE"
    )
    p.add_argument(
        "--log-every", type=int, default=10,
        help="Print status line every N cycles (default: 10, 0=never)"
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()

    # ── Image source + detector ───────────────────────────────────────────────

    if args.source == "mock":
        import numpy as np

        class _SyntheticSource:
            """Minimal ImageSource producing blank frames for MockDetector."""
            def read(self): return np.zeros((720, 1280, 3), dtype=np.uint8)
            def release(self): pass
            frame_width  = 1280
            frame_height = 720
            fps          = args.fps

        source   = _SyntheticSource()
        detector = MockDetector(
            frame_width=1280,
            frame_height=720,
            include_bystander=args.bystander,
            disappear_at_seconds=args.disappear,
        )
        print("[MAIN] Source:   Synthetic (mock frames)")
        print(f"[MAIN] Detector: MockDetector"
              + (" + bystander" if args.bystander else "")
              + (f" (disappears at {args.disappear}s)" if args.disappear else ""))

    elif args.source == "webcam":
        source   = WebcamSource(device_index=args.device)
        detector = MockDetector(frame_width=source.frame_width,
                                frame_height=source.frame_height)
        print(f"[MAIN] Source:   WebcamSource (device {args.device})")
        print("[MAIN] Detector: MockDetector "
              "(swap for YoloV8Detector when ready)")

    else:  # file
        if not args.video:
            print("ERROR: --source=file requires --video <path>")
            sys.exit(1)
        source   = VideoFileSource(path=args.video, loop=False)
        detector = MockDetector(frame_width=source.frame_width,
                                frame_height=source.frame_height)
        print(f"[MAIN] Source:   VideoFileSource ({args.video})")
        print("[MAIN] Detector: MockDetector "
              "(swap for YoloV8Detector when ready)")

    # ── Tracker ───────────────────────────────────────────────────────────────

    if args.tracker == "bytetrack":
        try:
            from implementations.bytetrack_tracker import ByteTrackTracker
            tracker = ByteTrackTracker()
            print("[MAIN] Tracker:  ByteTrackTracker")
        except ImportError:
            print("ERROR: ByteTrackTracker requires ultralytics.\n"
                  "       Install with: pip install ultralytics\n"
                  "       Or run without --tracker to use MockTracker.")
            sys.exit(1)
    else:
        tracker = MockTracker()
        print("[MAIN] Tracker:  MockTracker (IoU-based, no install needed)")

    # ── Re-ID model ───────────────────────────────────────────────────────────

    if args.reid == "osnet":
        try:
            from implementations.osnet_reid import OSNetReIDModel
            reid = OSNetReIDModel()
            print("[MAIN] Re-ID:    OSNetReIDModel (osnet_x0_25)")
        except ImportError:
            print("ERROR: OSNetReIDModel requires torchreid.\n"
                  "       Install with: pip install torchreid\n"
                  "       Or run without --reid to use MockReIDModel.")
            sys.exit(1)
    else:
        reid = MockReIDModel()
        print("[MAIN] Re-ID:    MockReIDModel (synthetic embeddings, no install needed)")

    # ── Motor controller ──────────────────────────────────────────────────────

    controller = PrintController(log_every_n=args.log_every)
    print("[MAIN] Controller: PrintController (swap for PwmController with motors)")

    # ── Beacon ────────────────────────────────────────────────────────────────

    beacon = MockBeaconReader(available=not args.no_beacon)
    print(f"[MAIN] Beacon:   MockBeaconReader "
          f"({'disabled' if args.no_beacon else 'synthetic RSSI'})")

    # ── Pipeline config ───────────────────────────────────────────────────────

    config = PipelineConfig(
        target_fps=args.fps,
        log_every_n_cycles=args.log_every,
    )
    print(f"[MAIN] Cycle rate: {args.fps} fps  |  "
          f"Lost grace: {config.lost_grace_cycles} cycles "
          f"({config.lost_grace_cycles / args.fps:.1f}s)\n")

    # ── Run ───────────────────────────────────────────────────────────────────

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


if __name__ == "__main__":
    main()
