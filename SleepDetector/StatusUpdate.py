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
    state_changed: bool
    frames: List[tuple[np.ndarray, datetime]] | None = None  # list of recent frames with their timestamps
