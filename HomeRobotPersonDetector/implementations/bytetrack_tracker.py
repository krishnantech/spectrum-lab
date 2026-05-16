"""
Implementation: ByteTrackTracker

Multi-object tracker using BYTETracker from the Ultralytics package.

    pip install ultralytics

BYTETracker is documented in the Ultralytics public API reference:
https://docs.ultralytics.com/reference/trackers/byte_tracker/

How it receives detections:
    BYTETracker.update() expects the raw Results object produced by
    model.predict(). Rather than constructing a bridge type, this class
    reads the cached Results directly from YoloV8Detector.last_results
    and passes results[0].boxes to BYTETracker.update().
    BYTETracker expects a Boxes object — not the outer Results — because
    it accesses .conf, .xywh, and .cls directly on its input.

    This means ByteTrackTracker must be paired with YoloV8Detector.
    Using it with MockDetector falls back to MockTracker behaviour
    (returns empty list) since MockDetector has no last_results.

    Reference: https://docs.ultralytics.com/reference/trackers/byte_tracker/

Note on track_id stability:
    IDs are stable within a session but reset on tracker.reset() or
    process restart. Do not use track_id as identity — that is the
    ReIDModel's responsibility.
"""

from types import SimpleNamespace
from typing import TYPE_CHECKING, List

import numpy as np

from interfaces import Tracker
from models import BoundingBox, Detection, Track

if TYPE_CHECKING:
    from implementations.yolov8_detector import YoloV8Detector


class ByteTrackTracker(Tracker):

    def __init__(
        self,
        detector: "YoloV8Detector",
        track_high_thresh: float = 0.25,
        track_low_thresh: float  = 0.1,
        new_track_thresh: float  = 0.25,
        track_buffer: int        = 30,
        match_thresh: float      = 0.8,
        frame_rate: int          = 10,
    ):
        """
        detector:          YoloV8Detector instance — provides last_results
                           which are passed directly to BYTETracker.update().
        track_high_thresh: confidence threshold for high-confidence detections.
        track_low_thresh:  confidence threshold for low-confidence detections.
        new_track_thresh:  minimum confidence to initialise a new track.
        track_buffer:      frames to keep a lost track alive before dropping.
                           At 10fps, buffer=30 means 3s of tolerance.
        match_thresh:      IoU threshold for matching detections to tracks.
        frame_rate:        pipeline fps — used to scale the track buffer.
        """
        try:
            from ultralytics.trackers.byte_tracker import BYTETracker
        except ImportError as e:
            raise ImportError(
                "ByteTrackTracker requires ultralytics. "
                "Install with: pip install ultralytics"
            ) from e

        self._detector = detector
        self._args = SimpleNamespace(
            track_high_thresh=track_high_thresh,
            track_low_thresh=track_low_thresh,
            new_track_thresh=new_track_thresh,
            track_buffer=track_buffer,
            match_thresh=match_thresh,
            fuse_score=True,
            mot20=False,
        )
        self._frame_rate = frame_rate
        self._tracker = BYTETracker(args=self._args, frame_rate=frame_rate)
        print(f"[TRACKER] ByteTrackTracker loaded — "
              f"buffer={track_buffer} frames  match_thresh={match_thresh}")

    def update(self, detections: List[Detection], frame: np.ndarray) -> List[Track]:
        """
        Pass the Boxes object from YoloV8Detector's cached Results directly to
        BYTETracker.update(). The detections argument is accepted for
        interface compatibility but not used here.

        BYTETracker.update() expects a Boxes-like object with .conf, .xywh,
        and .cls — not the outer Results object. results[0].boxes provides this.
        """
        results = self._detector.last_results
        if not results:
            return []
        assert len(results) == 1, (
            f"ByteTrackTracker expects single-frame input, got {len(results)} results"
        )
        boxes = results[0].boxes
        if boxes is None:
            return []

        stracks = self._tracker.update(boxes)

        # stracks is an ndarray of shape (N, 8): [x1, y1, x2, y2, track_id, score, cls, idx]
        return [
            Track(
                track_id=int(t[4]),
                box=BoundingBox(
                    x=float(t[0]),
                    y=float(t[1]),
                    w=float(t[2] - t[0]),
                    h=float(t[3] - t[1]),
                ),
            )
            for t in stracks
        ]

    def reset(self) -> None:
        """Re-instantiate BYTETracker to fully clear Kalman filter state."""
        from ultralytics.trackers.byte_tracker import BYTETracker
        self._tracker = BYTETracker(args=self._args, frame_rate=self._frame_rate)

    @property
    def active_track_count(self) -> int:
        return len(self._tracker.tracked_stracks)
