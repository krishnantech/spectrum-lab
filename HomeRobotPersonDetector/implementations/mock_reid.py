"""
Implementation: MockReIDModel

Returns synthetic embeddings and similarity scores without loading any
real model. Lets you test enrollment, identity matching, and recovery
thresholds before OSNet or any other Re-ID model is installed.

Each track_id gets a deterministic base embedding (seeded by its ID),
so the same person reliably scores high or low against the enrolled target.
After enrollment the enrolled track will consistently score above threshold;
all other tracks will score below it.
"""

from typing import List, Optional, Dict
import numpy as np

from interfaces import ReIDModel
from models import Track, ReIDResult


def _unit_vector(dim: int, seed: int) -> np.ndarray:
    """Deterministic unit vector seeded by track_id."""
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(dim).astype(np.float32)
    return v / np.linalg.norm(v)


class MockReIDModel(ReIDModel):

    EMBEDDING_DIM = 128

    def __init__(self, similarity_threshold: float = 0.75, noise: float = 0.04):
        """
        noise: small per-frame perturbation to simulate real embedding variance.
               Keep small enough that the enrolled track stays above threshold.
        """
        self._threshold = similarity_threshold
        self._noise = noise
        self._target_embedding: Optional[np.ndarray] = None
        # Cache base embeddings by track_id so the same person is consistent
        self._base_embeddings: Dict[int, np.ndarray] = {}

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _base_for(self, track_id: int) -> np.ndarray:
        if track_id not in self._base_embeddings:
            self._base_embeddings[track_id] = _unit_vector(self.EMBEDDING_DIM, seed=track_id)
        return self._base_embeddings[track_id]

    def _extract(self, track: Track) -> np.ndarray:
        """Extract a noisy-but-stable embedding for a track."""
        base = self._base_for(track.track_id)
        noise = np.random.default_rng().standard_normal(self.EMBEDDING_DIM).astype(np.float32)
        v = base + noise * self._noise
        return v / np.linalg.norm(v)

    def _cosine_similarity(self, embedding: np.ndarray) -> float:
        """Cosine similarity against stored target (dot product of unit vectors)."""
        if self._target_embedding is None:
            return 0.0
        sim = float(np.dot(self._target_embedding, embedding))
        return max(0.0, sim)  # Clamp — negative similarity means different person

    # ── ReIDModel interface ───────────────────────────────────────────────────

    def enroll(self, frame: np.ndarray, track: Track) -> None:
        """
        Store the embedding for this track as the reference identity.
        The frame argument is accepted for interface compatibility but
        not used — MockReIDModel derives embeddings from track_id alone.
        """
        embedding = self._base_for(track.track_id)  # Use clean base (no noise) for enrollment
        self._target_embedding = embedding
        print(f"[REID] Enrolled track_id={track.track_id}  "
              f"embedding_dim={self.EMBEDDING_DIM}")

    def process(self, frame: np.ndarray, tracks: List[Track]) -> List[ReIDResult]:
        """
        Return a ReIDResult for each track with its similarity to the enrolled target.
        Results are in the same order as the input tracks list.
        """
        results: List[ReIDResult] = []
        for track in tracks:
            embedding = self._extract(track)
            similarity = self._cosine_similarity(embedding)
            results.append(ReIDResult(
                track_id=track.track_id,
                similarity=round(similarity, 4),
            ))
        return results

    @property
    def is_enrolled(self) -> bool:
        return self._target_embedding is not None

    @property
    def similarity_threshold(self) -> float:
        return self._threshold
