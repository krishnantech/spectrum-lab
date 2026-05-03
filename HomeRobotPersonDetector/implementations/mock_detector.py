"""
Implementation: MockDetector

Returns synthetic detections without running any real model.
Use this to test pipeline control flow (tracking, state machine, motor
commands) before YOLOv8 is installed or on a machine without the model.

Simulates a target person moving in a horizontal sine wave across the frame.
An optional bystander can be enabled to exercise Re-ID discrimination.
A disappear_at_seconds parameter simulates target loss for recovery testing.
"""

import math
import time
from typing import List

import numpy as np

from interfaces import Detector
from models import BoundingBox, Detection


class MockDetector(Detector):

    def __init__(
        self,
        frame_width: int = 1280,
        frame_height: int = 720,
        confidence: float = 0.92,
        include_bystander: bool = False,
        disappear_at_seconds: float | None = None,
    ):
        """
        disappear_at_seconds: stop returning the target after this many seconds.
                               Useful for triggering and testing lost-target recovery.
        """
        self._w = frame_width
        self._h = frame_height
        self._confidence = confidence
        self._include_bystander = include_bystander
        self._disappear_at = disappear_at_seconds
        self._start = time.monotonic()

    def detect(self, frame: np.ndarray) -> List[Detection]:
        elapsed = time.monotonic() - self._start

        if self._disappear_at is not None and elapsed > self._disappear_at:
            return []

        detections: List[Detection] = []
        box_w, box_h = 80, 180

        # Target: oscillates horizontally across the frame
        t = elapsed * 0.3
        cx = self._w * (0.3 + 0.4 * math.sin(t))
        cy = self._h * 0.5
        detections.append(Detection(
            box=BoundingBox(x=cx - box_w / 2, y=cy - box_h / 2, w=box_w, h=box_h),
            confidence=self._confidence,
        ))

        # Optional bystander: moves in the opposite direction
        if self._include_bystander:
            cx2 = self._w * (0.7 - 0.2 * math.sin(t + 1.2))
            detections.append(Detection(
                box=BoundingBox(x=cx2 - box_w / 2, y=cy - box_h / 2, w=box_w, h=box_h),
                confidence=0.88,
            ))

        return detections

    @property
    def confidence_threshold(self) -> float:
        return 0.5
