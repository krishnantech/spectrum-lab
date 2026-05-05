"""
Core: RecoveryStateMachine

Implements the 5-state lost-target recovery logic.
Completely decoupled from the pipeline — receives events, returns
a RecoveryOutput with the recommended MotorCommand for that state.

States:
    TRACKING       Target visible and identity confirmed.
    SEARCH_SPIN    Rotate in place, scanning the last known direction.
    SEARCH_ADVANCE Move toward the last known position (dead-reckoning).
    BLE_HUNT       Follow BLE RSSI gradient toward the beacon.
    LOST_IDLE      Give up and alert the caregiver.

Transitions are time-based. All thresholds are configurable at construction.
"""

import time
from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional

from models import MotorCommand, BeaconReading


class RecoveryState(Enum):
    TRACKING       = auto()
    SEARCH_SPIN    = auto()
    SEARCH_ADVANCE = auto()
    BLE_HUNT       = auto()
    LOST_IDLE      = auto()


@dataclass(frozen=True)
class RecoveryOutput:
    """Immutable snapshot of the state machine's output for one frame."""
    state: RecoveryState
    command: MotorCommand
    alert_caregiver: bool = False
    message: str = ""


class RecoveryStateMachine:

    def __init__(
        self,
        spin_timeout: float    = 8.0,   # seconds before SEARCH_SPIN -> SEARCH_ADVANCE
        advance_timeout: float = 20.0,  # seconds before SEARCH_ADVANCE -> BLE_HUNT / LOST_IDLE
        hunt_timeout: float    = 45.0,  # seconds before BLE_HUNT -> LOST_IDLE
        spin_speed: float      = 0.4,   # rad/s during SEARCH_SPIN
        advance_speed: float   = 0.15,  # m/s during SEARCH_ADVANCE
    ):
        self._spin_timeout    = spin_timeout
        self._advance_timeout = advance_timeout
        self._hunt_timeout    = hunt_timeout
        self._spin_speed      = spin_speed
        self._advance_speed   = advance_speed

        self._state: RecoveryState = RecoveryState.TRACKING
        self._lost_at: Optional[float] = None

    # ── Public interface ──────────────────────────────────────────────────────

    @property
    def state(self) -> RecoveryState:
        return self._state

    def notify_target_found(self) -> None:
        """
        Call each cycle when the target track is confirmed visible.
        Resets state to TRACKING unconditionally.
        """
        self._state   = RecoveryState.TRACKING
        self._lost_at = None

    def notify_target_lost(self) -> None:
        """
        Call on the first cycle the target is no longer detected.
        Ignored if already in a recovery state (avoids resetting the timer
        on every subsequent frame while still lost).
        """
        if self._state == RecoveryState.TRACKING:
            self._lost_at = time.monotonic()
            self._state   = RecoveryState.SEARCH_SPIN


    def update(self, beacon: Optional[BeaconReading] = None) -> RecoveryOutput:
        """
        Advance the state machine for the current cycle and return the
        recommended MotorCommand. Call this every pipeline cycle regardless
        of tracking state — it is a no-op in TRACKING state.

        beacon: most recent BeaconReading from BeaconReader.read(), or None.
        """
        if self._state == RecoveryState.TRACKING:
            return RecoveryOutput(
                state=self._state,
                command=MotorCommand.stop(),
            )

        elapsed = time.monotonic() - self._lost_at if self._lost_at else 0.0

        if self._state == RecoveryState.SEARCH_SPIN:
            return self._update_search_spin(elapsed)

        if self._state == RecoveryState.SEARCH_ADVANCE:
            return self._update_search_advance(elapsed, beacon)

        if self._state == RecoveryState.BLE_HUNT:
            return self._update_ble_hunt(elapsed, beacon)

        # LOST_IDLE — terminal state until manual override or re-enrollment
        return RecoveryOutput(
            state=self._state,
            command=MotorCommand.stop(),
            alert_caregiver=True,
            message="Target lost. Awaiting caregiver override.",
        )

    def reset(self) -> None:
        """Return to TRACKING. Call after manual override or re-enrollment."""
        self._state   = RecoveryState.TRACKING
        self._lost_at = None

    # ── State handlers ────────────────────────────────────────────────────────

    def _update_search_spin(self, elapsed: float) -> RecoveryOutput:
        if elapsed > self._spin_timeout:
            self._state = RecoveryState.SEARCH_ADVANCE
        return RecoveryOutput(
            state=self._state,
            command=MotorCommand(linear=0.0, angular=self._spin_speed),
            message=f"Scanning — rotating in place ({elapsed:.1f}s)",
        )

    def _update_search_advance(
        self, elapsed: float, beacon: Optional[BeaconReading]
    ) -> RecoveryOutput:
        if elapsed > self._advance_timeout:
            beacon_available = beacon is not None and beacon.is_valid
            self._state = RecoveryState.BLE_HUNT if beacon_available else RecoveryState.LOST_IDLE
        return RecoveryOutput(
            state=self._state,
            command=MotorCommand(linear=self._advance_speed, angular=0.0),
            message=f"Advancing to last known position ({elapsed:.1f}s)",
        )

    def _update_ble_hunt(
        self, elapsed: float, beacon: Optional[BeaconReading]
    ) -> RecoveryOutput:
        if elapsed > self._hunt_timeout:
            self._state = RecoveryState.LOST_IDLE

        if beacon is not None and beacon.is_valid and beacon.direction is not None:
            # Proportional steer toward beacon direction (degrees -> rad/s)
            angular = max(-0.6, min(0.6, beacon.direction / 60.0))
            msg = f"BLE hunting — RSSI {beacon.rssi:.1f} dBm, bearing {beacon.direction:.0f}°"
        else:
            angular = self._spin_speed
            msg = "BLE hunting — no directional signal, spinning"

        return RecoveryOutput(
            state=self._state,
            command=MotorCommand(linear=0.1, angular=angular),
            message=msg,
        )
