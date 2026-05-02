"""
Interface: ImageSource

Abstracts the origin of video frames.
Swap implementations to switch between webcam, Pi camera, video file,
or RTSP stream without changing any downstream code.
"""

from abc import ABC, abstractmethod
import numpy as np


class ImageSource(ABC):

    @abstractmethod
    def read(self) -> np.ndarray:
        """
        Return the next frame as a BGR numpy array (H x W x 3),
        consistent with OpenCV convention.
        Raise StopIteration when the source is exhausted (e.g. end of video file).
        Raise RuntimeError if the source is unavailable (e.g. camera disconnected).
        """
        ...

    @abstractmethod
    def release(self) -> None:
        """Release any underlying hardware or file handles."""
        ...

    @property
    @abstractmethod
    def frame_width(self) -> int:
        """Frame width in pixels."""
        ...

    @property
    @abstractmethod
    def frame_height(self) -> int:
        """Frame height in pixels."""
        ...

    @property
    @abstractmethod
    def fps(self) -> float:
        """Nominal frames per second of the source."""
        ...

    def __enter__(self) -> "ImageSource":
        return self

    def __exit__(self, *_) -> None:
        self.release()
