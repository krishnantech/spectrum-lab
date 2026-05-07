"""
Implementation: MockTracker

Assigns stable track IDs using IoU overlap between frames.
No motion prediction or Kalman filtering — purely for pipeline testing.

Good enough to exercise the full pipeline loop (Re-ID, state machine,
motor commands) without installing ByteTrack or DeepSORT.
"""

from typing import List, Dict
import numpy as np

from interfaces import Tracker
from models import BoundingBox, Detection, Track


def _iou(a: BoundingBox, b: BoundingBox) -> float:
    """Intersection-over-union of two bounding boxes."""
    ax2, ay2 = a.x + a.w, a.y + a.h
    bx2, by2 = b.x + b.w, b.y + b.h

    ix1 = max(a.x, b.x)
    iy1 = max(a.y, b.y)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)

    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = a.area + b.area - inter
    return inter / union if union > 0 else 0.0


class MockTracker(Tracker):

    def __init__(self, iou_threshold: float = 0.3):
        self._iou_threshold = iou_threshold
        # Mutable internal state — Track objects here are working copies,
        # not the immutable ones returned to the pipeline.
        self._active: Dict[int, Track] = {}
        self._next_id = 1

    def update(self, detections: List[Detection], frame: np.ndarray) -> List[Track]:
        if not detections:
            self._active.clear()
            return []

        matched_ids: set[int] = set()
        output: List[Track] = []

        for det in detections:
            best_id, best_iou = None, 0.0
            for tid, track in self._active.items():
                iou = _iou(det.box, track.box)
                if iou > best_iou:
                    best_iou = iou
                    best_id = tid

            if best_id is not None and best_iou >= self._iou_threshold:
                # Matched existing track — create new immutable Track with updated box
                old = self._active[best_id]
                updated = Track(
                    track_id=old.track_id,
                    box=det.box,
                    frames_tracked=old.frames_tracked + 1,
                )
                self._active[best_id] = updated
                matched_ids.add(best_id)
                output.append(updated)
            else:
                # New person — assign a fresh ID
                new_track = Track(
                    track_id=self._next_id,
                    box=det.box,
                    frames_tracked=1,
                )
                self._active[self._next_id] = new_track
                matched_ids.add(self._next_id)
                self._next_id += 1
                output.append(new_track)

        # Drop tracks with no matching detection this frame
        lost = [tid for tid in self._active if tid not in matched_ids]
        for tid in lost:
            del self._active[tid]

        return output

    def reset(self) -> None:
        self._active.clear()
        self._next_id = 1

    @property
    def active_track_count(self) -> int:
        return len(self._active)
