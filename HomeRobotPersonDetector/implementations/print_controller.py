"""
Implementation: PrintController

Logs motor commands to stdout instead of driving real hardware.
Use during the learning phase to verify the pipeline generates the
correct commands without a chassis attached.

Output is structured for easy grepping:
    [MOTOR] linear=+0.20  angular=-0.35
    [MOTOR] STOP
    [MOTOR] Override ENABLED — command suppressed
"""

import time

from interfaces import MotorController
from models import MotorCommand


class PrintController(MotorController):

    def __init__(self, log_every_n: int = 1):
        """
        log_every_n: print every N calls to reduce terminal noise at 30 fps.
                     Set to 30 to print approximately once per second.
        """
        self._log_every_n = log_every_n
        self._call_count = 0
        self._override = False

    def send(self, command: MotorCommand) -> None:
        self._call_count += 1

        if self._override:
            if self._call_count % self._log_every_n == 0:
                print(
                    f"[MOTOR] Override ACTIVE — suppressed "
                    f"(linear={command.linear:+.2f}  angular={command.angular:+.2f})"
                )
            return

        if self._call_count % self._log_every_n == 0:
            print(f"[MOTOR] linear={command.linear:+.2f}  angular={command.angular:+.2f}")

    def stop(self) -> None:
        print(f"[MOTOR] STOP  (t={time.monotonic():.2f}s)")

    @property
    def is_override_active(self) -> bool:
        return self._override

    @is_override_active.setter
    def is_override_active(self, value: bool) -> None:
        if value != self._override:
            state = "ENABLED" if value else "DISABLED"
            print(f"[MOTOR] Override {state}")
        self._override = value
