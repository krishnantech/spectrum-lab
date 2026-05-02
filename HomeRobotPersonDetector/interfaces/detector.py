"""
Interface: Detector

Abstracts person detection from a single frame.
Swap implementations to switch between YOLOv8n, a mock synthetic detector,
MobileNet-SSD, etc.

Output: list[Detection] — one entry per person found in the frame.
No memory of previous frames. Every call is independent.
"""

from abc import ABC, abstractmethod
from typing import List
import numpy as np

from models import Detection


class Detector(ABC):

    @abstractmethod
    def detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Run person detection on a single BGR frame.

        Returns a list of Detection objects, one per person found.
        Returns an empty list if no people are detected.
        """
        ...

    @property
    @abstractmethod
    def confidence_threshold(self) -> float:
        """Minimum detection confidence to return. Configurable per implementation."""
        ...
