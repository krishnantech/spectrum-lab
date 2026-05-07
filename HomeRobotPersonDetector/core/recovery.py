"""
Core: RecoveryStateMachine

Implements the 5-state lost-target recovery logic.
Completely decoupled from the pipeline — receives events, returns
a RecoveryOutput with the recommended MotorCommand for that state.

States:
    TRACKING       Target visible and identity confirmed.
    SEARCH_SPIN    Rotate toward the side the target was last seen on.
    SEARCH_ADVANCE Move toward the direction the target was heading.
    BLE_HUNT       Follow BLE RSSI gradient toward the beacon.
    LOST_IDLE      Give up and alert the caregiver.

Transitions are time-based. All thresholds are configurable at construction.

LostContext:
    At the moment of loss the pipeline records where the target was last
    seen in the frame. This is passed to notify_target_lost() and used
    to bias both SEARCH_SPIN direction and SEARCH_ADVANCE steering —
    making recovery behaviour meaningfully better than "drive straight".

    horizontal_error: normalised horizontal offset of target at loss time.
        -1.0 = target was at the far left edge of frame
         0.0 = target was centred
        +1.0 = target was at the far right edge of frame

    The sign tells us which side to spin toward and which way to steer.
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
class LostContext:
    """
    Snapshot of target state at the moment tracking was lost.
    Passed to notify_target_lost() by the pipeline.

    horizontal_error: normalised cx offset at loss time, range [-1.0, +1.0].
        Negative = target was left of centre (spin/steer left to follow).
        Positive = target was right of centre (spin/steer right to follow).
        Zero     = target was centred when lost (spin direction arbitrary).
    """
    horizontal_error: float = 0.0


@dataclass(frozen=True)
class RecoveryOutput:
    """Immutable snapshot of the state machine's output for one cycle."""
    state: RecoveryState
    command: MotorCommand
    alert_caregiver: bool = False
    message: str = ""


class RecoveryStateMachine:

    def __init__(
        self,
        spin_timeout: float    = 8.0,    # seconds before SEARCH_SPIN -> SEARCH_ADVANCE
        advance_timeout: float = 20.0,   # seconds before SEARCH_ADVANCE -> BLE_HUNT/LOST_IDLE
        hunt_timeout: float    = 45.0,   # seconds before BLE_HUNT -> LOST_IDLE
        spin_speed: float      = 0.4,    # rad/s magnitude during SEARCH_SPIN
        advance_speed: float   = 0.15,   # m/s during SEARCH_ADVANCE
        advance_kp: float      = 0.3,    # proportional gain for SEARCH_ADVANCE steering
    ):
        self._spin_timeout    = spin_timeout
        self._advance_timeout = advance_timeout
        self._hunt_timeout    = hunt_timeout
        self._spin_speed      = spin_speed
        self._advance_speed   = advance_speed
        self._advance_kp      = advance_kp

        self._state: RecoveryState     = RecoveryState.TRACKING
        self._lost_at: Optional[float] = None
        self._ctx: LostContext         = LostContext()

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
        self._ctx     = LostContext()

    def notify_target_lost(self, context: Optional[LostContext] = None) -> None:
        """
        Call on the first cycle the target is no longer detected.
        Ignored if already in a recovery state (avoids resetting the timer
        on every subsequent frame while still lost).

        context: LostContext captured by the pipeline at the moment of loss.
                 If None, defaults to centred (no directional bias).
        """
        if self._state == RecoveryState.TRACKING:
            self._lost_at = time.monotonic()
            self._ctx     = context or LostContext()
            self._state   = RecoveryState.SEARCH_SPIN

    def update(self, beacon: Optional[BeaconReading] = None) -> RecoveryOutput:
        """
        Advance the state machine for the current cycle and return the
        recommended MotorCommand. Call every pipeline cycle — no-op in
        TRACKING state.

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
        self._ctx     = LostContext()

    # ── State handlers ────────────────────────────────────────────────────────

    def _update_search_spin(self, elapsed: float) -> RecoveryOutput:
        """
        Rotate toward the side the target was last seen on.

        horizontal_error < 0: target was left  → spin left  (angular < 0)
        horizontal_error > 0: target was right → spin right (angular > 0)
        horizontal_error = 0: spin right arbitrarily

        The error magnitude scales the initial spin speed so a target that
        just barely left frame (error ~0.9) gets a faster spin than one that
        disappeared from near centre (error ~0.1).
        """
        if elapsed > self._spin_timeout:
            self._state = RecoveryState.SEARCH_ADVANCE

        # Direction: positive error means target was to the right → spin right
        # (positive angular = counter-clockwise in ROS convention, but
        #  calibrate sign to your chassis in PwmController)
        direction = 1.0 if self._ctx.horizontal_error >= 0 else -1.0
        scale     = max(0.5, abs(self._ctx.horizontal_error))  # min 50% speed
        angular   = direction * self._spin_speed * scale

        return RecoveryOutput(
            state=self._state,
            command=MotorCommand(linear=0.0, angular=round(angular, 3)),
            message=(
                f"Spinning {'right' if direction > 0 else 'left'} toward last seen "
                f"position (err={self._ctx.horizontal_error:+.2f}, {elapsed:.1f}s)"
            ),
        )

    def _update_search_advance(
        self, elapsed: float, beacon: Optional[BeaconReading]
    ) -> RecoveryOutput:
        """
        Move toward the direction the target was last seen heading.

        Rather than driving straight, we apply a proportional angular
        correction based on the horizontal error at loss time — steering
        toward the side the target disappeared on.

        This is not true odometry-based navigation (that requires wheel
        encoders, which are a v3 concern), but it is meaningfully better
        than driving straight and hoping.
        """
        if elapsed > self._advance_timeout:
            beacon_available = beacon is not None and beacon.is_valid
            self._state = (
                RecoveryState.BLE_HUNT if beacon_available else RecoveryState.LOST_IDLE
            )

        # Steer toward the side the target disappeared on.
        # Positive error = target was right → positive angular (turn right).
        angular = self._advance_kp * self._ctx.horizontal_error
        angular = max(-0.4, min(0.4, angular))  # clamp to safe range

        return RecoveryOutput(
            state=self._state,
            command=MotorCommand(
                linear=self._advance_speed,
                angular=round(angular, 3),
            ),
            message=(
                f"Advancing toward last known direction "
                f"(err={self._ctx.horizontal_error:+.2f}, "
                f"angular={angular:+.2f}, {elapsed:.1f}s)"
            ),
        )

    def _update_ble_hunt(
        self, elapsed: float, beacon: Optional[BeaconReading]
    ) -> RecoveryOutput:
        """
        Navigate toward the strongest BLE signal.
        Uses RSSI direction hint if available, otherwise spins to scan.
        """
        if elapsed > self._hunt_timeout:
            self._state = RecoveryState.LOST_IDLE

        if beacon is not None and beacon.is_valid and beacon.direction is not None:
            angular = max(-0.6, min(0.6, beacon.direction / 60.0))
            msg = (
                f"BLE hunting — RSSI {beacon.rssi:.1f} dBm, "
                f"bearing {beacon.direction:.0f}° ({elapsed:.1f}s)"
            )
        else:
            angular = self._spin_speed
            msg = f"BLE hunting — no directional signal, spinning ({elapsed:.1f}s)"

        return RecoveryOutput(
            state=self._state,
            command=MotorCommand(linear=0.1, angular=round(angular, 3)),
            message=msg,
        )
