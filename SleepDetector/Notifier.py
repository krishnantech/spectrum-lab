from abc import ABC, abstractmethod
from StatusUpdate import StatusUpdate

class Notifier(ABC):
    """
    Generic notification interface.
    Concrete implementations decide how to expose status.
    """

    @abstractmethod
    def start(self):
        """Start any background services (web server, socket, etc.)."""
        pass

    @abstractmethod
    def publish(self, latestUpdate: StatusUpdate, allUpdates: list[StatusUpdate] | None = None, frames: list[tuple] | None = None):
        """Receive a new status update."""
        pass