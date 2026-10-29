"""
Implementation: PiCameraSource

Reads frames from a CSI-attached Raspberry Pi camera (CAM port) via picamera2.
For the Pi 5 + libcamera stack — not for USB webcams (use WebcamSource for those).

Requires:  sudo apt install -y python3-picamera2 python3-libcamera python3-kms++
           and a venv created with --system-site-packages.
"""

import numpy as np

from interfaces import ImageSource


class PiCameraSource(ImageSource):

    def __init__(
        self,
        camera_num: int = 0,
        width: int = 1280,
        height: int = 720,
        fps: float = 30.0,
    ):
        from picamera2 import Picamera2

        self._picam2 = Picamera2(camera_num=camera_num)
        # picamera2 format naming is reversed from array order:
        # "RGB888" produces a numpy array ordered [B, G, R] — matches OpenCV / this interface.
        config = self._picam2.create_video_configuration(
            main={"size": (width, height), "format": "RGB888"},
            controls={"FrameRate": fps},
        )
        self._picam2.configure(config)
        self._picam2.start()

        self._width = width
        self._height = height
        self._fps = fps

    def read(self) -> np.ndarray:
        frame = self._picam2.capture_array("main")
        if frame is None:
            raise RuntimeError("Pi camera read failed — libcamera stream dropped")
        return frame

    def release(self) -> None:
        self._picam2.stop()
        self._picam2.close()

    @property
    def frame_width(self) -> int:
        return self._width

    @property
    def frame_height(self) -> int:
        return self._height

    @property
    def fps(self) -> float:
        return self._fps
