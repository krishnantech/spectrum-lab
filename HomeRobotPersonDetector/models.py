"""
models.py — Shared immutable data types for the ChildGuard pipeline.

One type per pipeline phase:

    ImageSource  →  np.ndarray  (raw frame, not modelled here)
    Detector     →  Detection
    Tracker      →  Track
    ReIDModel    →  ReIDResult

Types are frozen dataclasses where possible (immutable, hashable).
ReIDResult is the exception — see note below.

Phases are composed in the pipeline by matching on track_id,
not by mutating each other's output types.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


# ── Primitives ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class BoundingBox:
    """
    Pixel-space bounding box. Origin is top-left, consistent with OpenCV convention.
    All values are floats to preserve sub-pixel precision from detector output.
    """
    x: float   # left edge
    y: float   # top edge
    w: float   # width
    h: float   # height

    @property
    def cx(self) -> float:
        """Horizontal centre."""
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        """Vertical centre."""
        return self.y + self.h / 2

    @property
    def area(self) -> float:
        return self.w * self.h


# ── Phase outputs ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Detection:
    """
    Output of the Detector for a single person found in a frame.
    Produced independently per frame — no memory of previous frames.
    """
    box: BoundingBox
    confidence: float   # 0.0–1.0 from the object detector


@dataclass(frozen=True)
class Track:
    """
    Output of the Tracker for a single person across frames.
    track_id is stable within a session but resets between sessions —
    do not use as identity. Identity is the ReIDModel's responsibility.
    """
    track_id: int
    box: BoundingBox
    frames_tracked: int = 0


@dataclass(frozen=True)
class ReIDResult:
    """
    Output of the ReIDModel for a single track.

    Contains only the similarity score, not the raw embedding.
    The pipeline only needs similarity to pick the target track —
    the embedding itself stays inside the ReIDModel layer.

    frozen=True is safe here because there is no numpy array field.
    If you later need to expose the embedding (e.g. for enrollment-from-track),
    add it as an optional bytes field:
        embedding_bytes: bytes | None = None
    and recover the array with:
        np.frombuffer(result.embedding_bytes, dtype=np.float32)
    """
    track_id: int
    similarity: float   # cosine similarity vs. enrolled target, 0.0–1.0


# ── Motor and beacon I/O ──────────────────────────────────────────────────────

@dataclass(frozen=True)
class MotorCommand:
    """
    Velocity command sent to the MotorController.
    linear:  forward/backward speed  (m/s, positive = forward)
    angular: rotational speed         (rad/s, positive = counter-clockwise)
    """
    linear: float = 0.0
    angular: float = 0.0

    @staticmethod
    def stop() -> MotorCommand:
        return MotorCommand(linear=0.0, angular=0.0)


@dataclass(frozen=True)
class BeaconReading:
    """
    A single BLE beacon observation.
    rssi:      received signal strength in dBm (less negative = stronger = closer)
    direction: estimated bearing in degrees relative to robot forward axis.
               None if the implementation cannot estimate direction (RSSI-only).
    """
    rssi: float
    direction: float | None = None

    @property
    def is_valid(self) -> bool:
        """RSSI below -100 dBm is typically at or below the noise floor."""
        return self.rssi > -100.0
