"""
Interface: BeaconReader

Abstracts BLE beacon signal reading.
Swap implementations to switch between:
  - MockBeaconReader:   returns synthetic RSSI (learning phase, no hardware)
  - BleBeaconReader:    reads real RSSI from a USB BLE dongle
  - NullBeaconReader:   always returns None (beacon not present or not worn)

The beacon supplements CV tracking during occlusion. It is not required
for the system to function, but significantly improves recovery time.
"""

from abc import ABC, abstractmethod
from typing import Optional
from models import BeaconReading


class BeaconReader(ABC):

    @abstractmethod
    def read(self) -> Optional[BeaconReading]:
        """
        Return the most recent beacon reading, or None if unavailable.

        Non-blocking — returns the last cached value rather than waiting
        for a new one. BLE updates at ~5-10 Hz while the pipeline runs
        at 30 fps, so most calls will return a cached reading.

        Returns None if the beacon has never been seen or is out of range.
        """
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """
        True if a beacon has been detected within the last ~5 seconds.
        Used by the recovery state machine to decide whether to enter
        BLE_HUNT state.
        """
        ...

    @abstractmethod
    def start(self) -> None:
        """Begin scanning for beacon signals in the background."""
        ...

    @abstractmethod
    def stop(self) -> None:
        """Stop scanning and release BLE hardware resources."""
        ...
