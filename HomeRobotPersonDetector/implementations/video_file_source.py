"""
Implementation: VideoFileSource

Reads frames from a local video file.
Swap in place of WebcamSource for reproducible pipeline testing.
"""

import cv2
import numpy as np

from interfaces import ImageSource


class VideoFileSource(ImageSource):

    def __init__(self, path: str, loop: bool = False):
        """
        path: path to video file (mp4, avi, etc.)
        loop: if True, restart from the beginning when the file ends
              instead of raising StopIteration. Useful for long-running tests.
        """
        self._path = path
        self._loop = loop
        self._cap = self._open()

    def _open(self) -> cv2.VideoCapture:
        cap = cv2.VideoCapture(self._path)
        if not cap.isOpened():
            raise RuntimeError(f"Could not open video file: {self._path}")
        return cap

    def read(self) -> np.ndarray:
        ok, frame = self._cap.read()
        if not ok:
            if self._loop:
                self._cap.release()
                self._cap = self._open()
                ok, frame = self._cap.read()
                if not ok:
                    raise RuntimeError("Failed to loop video file")
            else:
                raise StopIteration("Video file exhausted")
        return frame

    def release(self) -> None:
        self._cap.release()

    @property
    def frame_width(self) -> int:
        return int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))

    @property
    def frame_height(self) -> int:
        return int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    @property
    def fps(self) -> float:
        v = self._cap.get(cv2.CAP_PROP_FPS)
        return v if v > 0 else 30.0
