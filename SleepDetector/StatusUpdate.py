from dataclasses import dataclass
from datetime import datetime
import numpy as np
from typing import List

@dataclass
class StatusUpdate:
    timestamp: datetime
    avg_motion: float
    quiet_minutes: int
    sleep_detected: bool
    frames: List[np.ndarray] | None = None  # list of frames instead of single frame