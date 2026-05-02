"""
Interface: MotorController

Abstracts motor output.
Swap implementations to switch between:
  - PrintController:        logs commands to stdout (learning phase, no hardware)
  - SimController:          drives a simulated robot in a test environment
  - PwmController:          sends PWM signals to a real motor driver (rover phase)
  - RosCmdVelController:    publishes to ROS2 cmd_vel topic
"""

from abc import ABC, abstractmethod
from models import MotorCommand


class MotorController(ABC):

    @abstractmethod
    def send(self, command: MotorCommand) -> None:
        """
        Execute a velocity command.
        Should be non-blocking — fire and return immediately.
        The pipeline calls this at frame rate; the motor driver handles smoothing.
        Must be a no-op when is_override_active is True.
        """
        ...

    @abstractmethod
    def stop(self) -> None:
        """
        Immediately halt all motors.
        Must be safe to call from any thread (e.g. watchdog, signal handler).
        Takes priority over send() regardless of override state.
        """
        ...

    @property
    @abstractmethod
    def is_override_active(self) -> bool:
        """
        True if manual override is currently active (caregiver is using joystick).
        When True, the pipeline must not call send() — the override controller
        has exclusive motor access.
        """
        ...

    @is_override_active.setter
    @abstractmethod
    def is_override_active(self, value: bool) -> None:
        ...
