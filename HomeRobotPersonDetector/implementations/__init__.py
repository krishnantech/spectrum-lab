"""
implementations/__init__.py

Always-available exports (zero dependencies beyond opencv + numpy):
    WebcamSource, VideoFileSource
    MockDetector, MockTracker, MockReIDModel
    PrintController, MockBeaconReader

Conditionally-available exports (require pip install):
    YoloV8Detector    — requires: pip install ultralytics
    ByteTrackTracker  — requires: pip install ultralytics
    OSNetReIDModel    — requires: pip install torchreid

The three real-model implementations are NOT imported here at module level.
Import them directly where needed:

    from implementations.yolov8_detector import YoloV8Detector
    from implementations.bytetrack_tracker import ByteTrackTracker
    from implementations.osnet_reid import OSNetReIDModel

This ensures the package imports cleanly on a fresh Pi with only
opencv + numpy installed, before the real models are available.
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
