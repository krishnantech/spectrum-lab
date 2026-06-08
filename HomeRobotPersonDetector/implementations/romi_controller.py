"""
Implementation: RomiController

MotorController for the Pololu Romi 32u4 chassis driven by a Raspberry Pi
over I2C. Assumes the 32u4 has been flashed with Pololu's
`a-star-32u4-pi-slave` Demo sketch, which exposes signed int16 leftMotor /
rightMotor fields at offsets 6 and 8 of the shared Data struct. PWM is
clamped to +/-300 (safe ceiling; the Motors library's absolute max is +/-400).

Setup on the Pi:
    sudo raspi-config              # Interface Options -> I2C -> Enable
    pip install smbus2
    sudo i2cdetect -y 1            # should show 0x14

(linear m/s, angular rad/s) is mapped to per-wheel m/s via the standard
differential-drive formula:

    v_left  = linear - angular * wheel_base / 2
    v_right = linear + angular * wheel_base / 2

then scaled linearly to int16 PWM by `max_wheel_mps`. Calibrate
`max_wheel_mps` by timing a known distance at full PWM.

The pi-slave sketch has its own ~500 ms watchdog that zeroes the motors if
no I2C write arrives in that window, so a pipeline crash is self-stopping.
The pipeline's `run()` finally block also calls `stop()` on clean exit.
"""

import struct
import time

from interfaces import MotorController
from models import MotorCommand


# Offset of leftMotor (int16) in the a-star-32u4-pi-slave Data struct.
# rightMotor sits at offset 8 (immediately after leftMotor's 2 bytes), so
# a single 4-byte block write at offset 6 sets both.
_MOTOR_OFFSET = 6

_DEFAULT_ADDR = 0x14


class RomiController(MotorController):

    def __init__(
        self,
        bus_num: int = 1,
        address: int = _DEFAULT_ADDR,
        wheel_base_m: float = 0.149,
        max_wheel_mps: float = 0.45,
        max_pwm: int = 300,
    ):
        """
        bus_num:       Linux I2C bus index (1 on Pi 3/4/5).
        address:       Romi slave address set by the pi-slave sketch.
        wheel_base_m:  distance between wheel contact patches. Romi 32u4
                       chassis is ~0.149 m.
        max_wheel_mps: wheel speed at full PWM. Tune by timing a known
                       distance — fresh-battery Romi tops out near 0.45 m/s.
        max_pwm:       absolute PWM cap. Romi32U4Motors accepts +/-400;
                       300 leaves headroom for spikes.
        """
        try:
            from smbus2 import SMBus
        except ImportError as e:
            raise ImportError(
                "RomiController requires smbus2. "
                "Install with: pip install smbus2"
            ) from e

        self._bus = SMBus(bus_num)
        self._addr = address
        self._wheel_base = wheel_base_m
        self._max_mps = max_wheel_mps
        self._max_pwm = max_pwm
        self._override = False

        self._write_motors(0, 0)
        print(
            f"[MOTOR] RomiController on i2c-{bus_num} addr=0x{address:02x}  "
            f"wheel_base={wheel_base_m}m  max={max_wheel_mps}m/s -> +/-{max_pwm} PWM"
        )

    def _write_motors(self, left_pwm: int, right_pwm: int) -> None:
        data = list(struct.pack("<hh", left_pwm, right_pwm))
        self._bus.write_i2c_block_data(self._addr, _MOTOR_OFFSET, data)
        # Matches the 100us pacing in Pololu's reference a_star.py — gives
        # the 32u4's Wire ISR time to drain before the next transfer.
        time.sleep(0.0001)

    def _to_pwm(self, wheel_mps: float) -> int:
        clamped = max(-self._max_mps, min(self._max_mps, wheel_mps))
        return int(round(clamped * self._max_pwm / self._max_mps))

    def send(self, command: MotorCommand) -> None:
        if self._override:
            return
        half_base = self._wheel_base / 2.0
        v_left  = command.linear - command.angular * half_base
        v_right = command.linear + command.angular * half_base
        self._write_motors(self._to_pwm(v_left), self._to_pwm(v_right))

    def stop(self) -> None:
        self._write_motors(0, 0)
        print(f"[MOTOR] STOP  (t={time.monotonic():.2f}s)")

    @property
    def is_override_active(self) -> bool:
        return self._override

    @is_override_active.setter
    def is_override_active(self, value: bool) -> None:
        if value != self._override:
            print(f"[MOTOR] Override {'ENABLED' if value else 'DISABLED'}")
        self._override = value
        if value:
            self._write_motors(0, 0)
