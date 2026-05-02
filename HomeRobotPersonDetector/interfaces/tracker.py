"""
Interface: Tracker

Abstracts multi-object tracking across frames.
Assigns short-term persistent IDs to detections using motion models
(Kalman filter + Hungarian matching in typical implementations).

Output: list[Track] — one entry per currently active tracked person.

Note: track_id values are session-local and arbitrary.
      Identity verification is the ReIDModel's responsibility, not the tracker's.
"""

from abc import ABC, abstractmethod
from typing import List
import numpy as np

from models import Detection, Track


class Tracker(ABC):

    @abstractmethod
    def update(self, detections: List[Detection], frame: np.ndarray) -> List[Track]:
        """
        Ingest new detections for the current frame and return updated tracks.

        - Assigns and maintains track_id values across frames.
        - Handles brief occlusions via motion prediction (implementation-dependent).
        - Drops tracks that have been lost for too many consecutive frames.

        Returns an empty list if no tracks are active.
        """
        ...

    @abstractmethod
    def reset(self) -> None:
        """Clear all active tracks. Call when the scene changes significantly."""
        ...

    @property
    @abstractmethod
    def active_track_count(self) -> int:
        """Number of currently active tracks."""
        ...
