"""
Implementation: ByteTrackTracker

Multi-object tracker using ByteTrack, which ships inside the Ultralytics
package alongside YOLOv8. No separate install needed beyond:

    pip install ultralytics

ByteTrack assigns stable track IDs using a Kalman filter for motion
prediction and IoU + appearance matching. It handles brief occlusions
(a few frames) automatically without needing Re-ID — Re-ID is only
needed for longer absences (different rooms, etc.), which is handled
by the pipeline's recovery state machine.

Note on track_id stability:
    IDs are stable within a session but reset if the tracker is reset
    or the process restarts. Do not use track_id as identity — that is
    the ReIDModel's responsibility.
"""

from typing import List

import numpy as np

from interfaces import Tracker
from models import BoundingBox, Detection, Track


class ByteTrackTracker(Tracker):

    def __init__(self, track_high_thresh: float = 0.5,
                       track_low_thresh: float = 0.1,
                       new_track_thresh: float = 0.6,
                       track_buffer: int = 30,
                       match_thresh: float = 0.8):
        """
        track_high_thresh: confidence threshold for initiating new tracks
        track_low_thresh:  confidence threshold for low-confidence detections
                           (ByteTrack's two-stage matching uses these)
        new_track_thresh:  minimum confidence to create a brand-new track
        track_buffer:      frames to keep a lost track alive before dropping it.
                           At 30 fps, buffer=30 means ~1 second of tolerance.
        match_thresh:      IoU threshold for matching detections to tracks
        """
        # Import here so the module can be imported without ultralytics installed,
        # failing clearly at instantiation time rather than import time.
        try:
            from ultralytics.trackers.byte_tracker import BYTETracker
            from types import SimpleNamespace
        except ImportError as e:
            raise ImportError(
                "ByteTrackTracker requires ultralytics. "
                "Install with: pip install ultralytics"
            ) from e

        # BYTETracker expects its config as a namespace object
        args = SimpleNamespace(
            track_high_thresh=track_high_thresh,
            track_low_thresh=track_low_thresh,
            new_track_thresh=new_track_thresh,
            track_buffer=track_buffer,
            match_thresh=match_thresh,
            mot20=False,
        )
        self._tracker = BYTETracker(args, frame_rate=30)
        self._frame_count = 0

    def update(self, detections: List[Detection], frame: np.ndarray) -> List[Track]:
        self._frame_count += 1

        if not detections:
            # Still call update so the Kalman filter advances and drops stale tracks
            results = self._tracker.update(
                np.empty((0, 6), dtype=np.float32),
                frame
            )
            return []

        # ByteTracker expects detections as (x1, y1, x2, y2, confidence, class_id)
        # We have one class (person = 0) and xyxy coords derived from xywh.
        det_array = np.array([
            [
                d.box.x,
                d.box.y,
                d.box.x + d.box.w,
                d.box.y + d.box.h,
                d.confidence,
                0,              # class_id: 0 = person
            ]
            for d in detections
        ], dtype=np.float32)

        results = self._tracker.update(det_array, frame)

        tracks: List[Track] = []
        for r in results:
            # BYTETracker result fields: tlwh (top-left-width-height), track_id, score
            tlwh = r.tlwh
            tracks.append(Track(
                track_id=int(r.track_id),
                box=BoundingBox(
                    x=float(tlwh[0]),
                    y=float(tlwh[1]),
                    w=float(tlwh[2]),
                    h=float(tlwh[3]),
                ),
                frames_tracked=int(r.tracklet_len),
            ))

        return tracks

    def reset(self) -> None:
        try:
            from ultralytics.trackers.byte_tracker import BYTETracker
            from types import SimpleNamespace
        except ImportError:
            return
        # Re-instantiate to fully clear internal Kalman filter state
        args = self._tracker.args if hasattr(self._tracker, 'args') else SimpleNamespace()
        self._tracker = BYTETracker(args, frame_rate=30)
        self._frame_count = 0

    @property
    def active_track_count(self) -> int:
        return len(self._tracker.tracked_stracks)
