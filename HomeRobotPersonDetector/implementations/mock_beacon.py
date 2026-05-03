"""
Implementation: MockBeaconReader

Returns synthetic BLE RSSI readings without real hardware.
Runs a background thread at ~8 Hz (matching real BLE update rate) to
simulate how the live system will behave — non-blocking reads return
the most recent cached value.

RSSI gradually strengthens over time after start() is called, simulating
the robot moving toward the beacon during BLE_HUNT recovery.
"""

import math
import random
import threading
import time
from typing import Optional

from interfaces import BeaconReader
from models import BeaconReading


class MockBeaconReader(BeaconReader):

    def __init__(
        self,
        base_rssi: float = -65.0,
        noise_db: float = 3.0,
        available: bool = True,
        update_hz: float = 8.0,
    ):
        """
        base_rssi:   baseline signal strength in dBm (typical indoor: -55 to -80)
        noise_db:    random noise amplitude in dB
        available:   set False to simulate "no beacon worn" scenario —
                     is_available() will return False and read() will return None
        update_hz:   how often the background thread refreshes the reading
        """
        self._base_rssi = base_rssi
        self._noise_db = noise_db
        self._available = available
        self._interval = 1.0 / update_hz

        self._latest: Optional[BeaconReading] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._start_time: float = 0.0

    def start(self) -> None:
        self._running = True
        self._start_time = time.monotonic()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="MockBeacon")
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
        self._thread = None

    def read(self) -> Optional[BeaconReading]:
        if not self._available:
            return None
        return self._latest

    def is_available(self) -> bool:
        return (
            self._available
            and self._latest is not None
            and self._latest.is_valid
        )

    # ── Background thread ─────────────────────────────────────────────────────

    def _loop(self) -> None:
        while self._running:
            elapsed = time.monotonic() - self._start_time

            # Simulate signal strengthening as robot approaches beacon
            improvement = 5.0 * math.tanh(elapsed / 20.0)
            rssi = self._base_rssi + improvement + random.gauss(0.0, self._noise_db)

            # Simulate a slowly rotating direction hint
            direction = math.degrees(math.sin(elapsed * 0.2)) * 30.0

            self._latest = BeaconReading(rssi=rssi, direction=direction)
            time.sleep(self._interval)
