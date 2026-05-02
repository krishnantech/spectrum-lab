"""
Interface: ReIDModel

Abstracts person re-identification.

Takes the current frame and a list of active tracks, and returns a
ReIDResult for each track — containing the track_id and its cosine
similarity to the enrolled target embedding.

The raw embedding stays inside the implementation. Downstream code
only needs the similarity score to pick the target track.

Enrollment flow:
    1. Caregiver taps a person in the video feed.
    2. Pipeline calls enroll(frame, track) with that track.
    3. ReIDModel extracts and stores the embedding as the query vector.
    4. All subsequent process() calls compare against that stored vector.
"""

from abc import ABC, abstractmethod
from typing import List
import numpy as np

from models import Track, ReIDResult


class ReIDModel(ABC):

    @abstractmethod
    def enroll(self, frame: np.ndarray, track: Track) -> None:
        """
        Extract an embedding from the given track's bounding box in the frame
        and store it as the reference target identity.

        Overwrites any previously enrolled identity.
        Call this when the caregiver selects the target child.
        """
        ...

    @abstractmethod
    def process(self, frame: np.ndarray, tracks: List[Track]) -> List[ReIDResult]:
        """
        Extract an embedding for each track and compute its cosine similarity
        against the enrolled target embedding.

        Returns one ReIDResult per track, in the same order as the input list.
        Returns an empty list if tracks is empty.

        If no target has been enrolled yet, all similarity scores will be 0.0.

        Implementations may skip re-embedding tracks updated very recently
        (e.g. only re-run every N frames per track) to reduce compute load.
        """
        ...

    @property
    @abstractmethod
    def is_enrolled(self) -> bool:
        """True if a target identity has been enrolled."""
        ...

    @property
    @abstractmethod
    def similarity_threshold(self) -> float:
        """
        Minimum similarity score for a track to be considered the target.
        Tracks below this value should not be followed.
        Typical starting value: 0.75. Tune empirically per environment.
        """
        ...
