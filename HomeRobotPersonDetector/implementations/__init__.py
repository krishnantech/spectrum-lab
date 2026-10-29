"""
implementations/__init__.py

Always-available exports (zero dependencies beyond opencv + numpy):
    WebcamSource, VideoFileSource
    MockDetector, MockTracker, MockReIDModel
    PrintController, MockBeaconReader

Conditionally-available exports (require pip install ultralytics):
    YoloV8Detector      — real person detector
    ByteTrackTracker    — real multi-object tracker

Conditionally-available exports (require pip install torchreid):
    OSNetReIDModel      — real person Re-ID

Conditionally-available exports (require apt install python3-picamera2
and a venv with --system-site-packages — Raspberry Pi only):
    PiCameraSource      — CSI camera via libcamera / picamera2

Real-model and Pi-only implementations are NOT imported at module level
so the package loads cleanly with only opencv + numpy installed.
Import them directly:

    from implementations.yolov8_detector import YoloV8Detector
    from implementations.bytetrack_tracker import ByteTrackTracker
    from implementations.osnet_reid import OSNetReIDModel
    from implementations.picamera_source import PiCameraSource
"""

from .webcam_source import WebcamSource
from .video_file_source import VideoFileSource
from .mock_detector import MockDetector
from .mock_tracker import MockTracker
from .mock_reid import MockReIDModel
from .print_controller import PrintController
from .mock_beacon import MockBeaconReader

__all__ = [
    # Real image sources
    "WebcamSource",
    "VideoFileSource",
    # Mocks — zero-dependency, always available
    "MockDetector",
    "MockTracker",
    "MockReIDModel",
    "MockBeaconReader",
    # Hardware stub
    "PrintController",
    # Real models — import directly, not via this package
    # "YoloV8Detector"    ->  from implementations.yolov8_detector import YoloV8Detector
    # "ByteTrackTracker"  ->  from implementations.bytetrack_tracker import ByteTrackTracker
    # "OSNetReIDModel"    ->  from implementations.osnet_reid import OSNetReIDModel
]
