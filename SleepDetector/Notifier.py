from abc import ABC, abstractmethod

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
    def publish(self, update: StatusUpdate):
        """Receive a new status update."""
        pass