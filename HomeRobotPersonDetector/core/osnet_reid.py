"""
Implementation: OSNetReIDModel

Person re-identification using OSNet via the torchreid library.

    pip install torchreid

OSNet (Omni-Scale Network) is a lightweight CNN designed specifically
for person re-ID. The x0.25 variant is the smallest and fastest —
suitable for real-time inference on a Raspberry Pi 5.

Model sizes and approximate RPi5 inference times (CPU, INT8):
    osnet_x0_25   ~1.0 MB   ~8–12 ms/crop    ← recommended for RPi5
    osnet_x0_5    ~2.2 MB   ~15–20 ms/crop
    osnet_x1_0    ~6.7 MB   ~35–50 ms/crop

The model is downloaded automatically on first instantiation and cached
in ~/.cache/torchreid/. Subsequent runs use the cached weights.

Enrollment:
    Call enroll(frame, track) once when the caregiver selects the child.
    This crops the track's bounding box, runs it through OSNet, and stores
    the resulting 512-d unit vector as the query embedding.

Per-frame usage:
    Call process(frame, tracks) each frame (or every N frames).
    Returns one ReIDResult per track with cosine similarity vs. the
    enrolled embedding. Similarity >= similarity_threshold means the
    pipeline should consider that track to be the target child.
"""

from __future__ import annotations

from typing import List, Optional
import numpy as np

from interfaces import ReIDModel
from models import Track, ReIDResult


# Input size expected by all OSNet variants
_INPUT_W = 128
_INPUT_H = 256


def _crop_and_resize(frame: np.ndarray, track: Track) -> np.ndarray:
    """
    Crop the track's bounding box from the frame and resize to OSNet input size.
    Clamps the box to frame boundaries to handle edge cases where the detector
    returns boxes that slightly exceed the frame dimensions.
    """
    import cv2

    h, w = frame.shape[:2]
    x1 = max(0, int(track.box.x))
    y1 = max(0, int(track.box.y))
    x2 = min(w, int(track.box.x + track.box.w))
    y2 = min(h, int(track.box.y + track.box.h))

    if x2 <= x1 or y2 <= y1:
        # Degenerate box — return a blank crop rather than crashing
        return np.zeros((_INPUT_H, _INPUT_W, 3), dtype=np.uint8)

    crop = frame[y1:y2, x1:x2]
    return cv2.resize(crop, (_INPUT_W, _INPUT_H))


def _preprocess(crop: np.ndarray) -> "torch.Tensor":
    """
    Normalise a BGR crop to a float32 tensor in the format OSNet expects:
    shape (1, 3, H, W), ImageNet mean/std normalisation, RGB channel order.
    """
    import torch

    # BGR -> RGB
    rgb = crop[:, :, ::-1].astype(np.float32) / 255.0

    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std  = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    rgb  = (rgb - mean) / std

    # HWC -> CHW -> NCHW
    tensor = torch.from_numpy(rgb.transpose(2, 0, 1)).unsqueeze(0)
    return tensor


class OSNetReIDModel(ReIDModel):

    def __init__(
        self,
        model_name: str = "osnet_x0_25",
        similarity_threshold: float = 0.75,
        reid_every_n_frames: int = 5,
    ):
        """
        model_name:           OSNet variant. osnet_x0_25 recommended for RPi5.
        similarity_threshold: cosine similarity cutoff to consider a track as target.
                              Start at 0.75 and tune empirically in your environment.
        reid_every_n_frames:  skip Re-ID for tracks seen fewer than this many frames
                              ago. Reduces compute at 30 fps without meaningful lag.
        """
        try:
            import torch
            import torchreid
        except ImportError as e:
            raise ImportError(
                "OSNetReIDModel requires torchreid. "
                "Install with: pip install torchreid"
            ) from e

        import torch

        self._threshold = similarity_threshold
        self._reid_every_n = reid_every_n_frames
        self._target_embedding: Optional[np.ndarray] = None

        # Per-track frame counter to throttle Re-ID calls
        self._last_reid_frame: dict[int, int] = {}
        self._frame_count = 0

        # Build model
        self._device = torch.device("cpu")  # RPi5 has no CUDA; MPS not applicable
        self._model = torchreid.models.build_model(
            name=model_name,
            num_classes=1,          # num_classes unused at inference time
            pretrained=True,        # downloads weights on first run
            use_gpu=False,
        )
        self._model.eval()
        self._model.to(self._device)
        print(f"[REID] OSNet model '{model_name}' loaded on {self._device}")

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _embed(self, frame: np.ndarray, track: Track) -> np.ndarray:
        """Extract a unit-normalised embedding for a single track crop."""
        import torch

        crop = _crop_and_resize(frame, track)
        tensor = _preprocess(crop).to(self._device)
        with torch.no_grad():
            features = self._model(tensor)                  # (1, 512)
        vec = features.squeeze().cpu().numpy().astype(np.float32)
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 1e-6 else vec

    def _cosine_similarity(self, embedding: np.ndarray) -> float:
        if self._target_embedding is None:
            return 0.0
        sim = float(np.dot(self._target_embedding, embedding))
        return max(0.0, min(1.0, sim))

    def _should_reid(self, track_id: int) -> bool:
        last = self._last_reid_frame.get(track_id, -999)
        return (self._frame_count - last) >= self._reid_every_n

    # ── ReIDModel interface ───────────────────────────────────────────────────

    def enroll(self, frame: np.ndarray, track: Track) -> None:
        embedding = self._embed(frame, track)
        self._target_embedding = embedding
        print(
            f"[REID] Enrolled track_id={track.track_id}  "
            f"box=({track.box.x:.0f},{track.box.y:.0f},"
            f"{track.box.w:.0f}x{track.box.h:.0f})"
        )

    def process(self, frame: np.ndarray, tracks: List[Track]) -> List[ReIDResult]:
        self._frame_count += 1
        results: List[ReIDResult] = []

        for track in tracks:
            if self._should_reid(track.track_id):
                embedding = self._embed(frame, track)
                similarity = self._cosine_similarity(embedding)
                self._last_reid_frame[track.track_id] = self._frame_count
            else:
                # Track was Re-IDed recently — return 0.0 as a safe placeholder.
                # The pipeline will use the most recent result from the previous
                # frame stored externally. See pipeline.py for caching logic.
                similarity = 0.0

            results.append(ReIDResult(
                track_id=track.track_id,
                similarity=round(similarity, 4),
            ))

        # Clean up stale entries for tracks that are no longer active
        active_ids = {t.track_id for t in tracks}
        stale = [tid for tid in self._last_reid_frame if tid not in active_ids]
        for tid in stale:
            del self._last_reid_frame[tid]

        return results

    @property
    def is_enrolled(self) -> bool:
        return self._target_embedding is not None

    @property
    def similarity_threshold(self) -> float:
        return self._threshold
