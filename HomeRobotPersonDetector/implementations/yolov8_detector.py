"""
Implementation: YoloV8Detector

Person detection using YOLOv8n via the Ultralytics package.

    pip install ultralytics

Only persons are returned (COCO class 0). All other detected classes
are discarded.

Results caching:
    detect() caches the raw Ultralytics Results object from model.predict()
    in self.last_results. ByteTrackTracker reads this directly via
    detector.last_results, passing it straight to BYTETracker.update().

    ByteTrackTracker reads detector.last_results and passes results[0].boxes
    to BYTETracker.update(). BYTETracker expects a Boxes object (not the outer
    Results), because it accesses .conf, .xywh, and .cls directly.

Model download:
    Weights (~6MB) are downloaded automatically on first instantiation
    and cached in ~/.cache/ultralytics/.

NCNN export for faster RPi5 inference (run once, optional):
    from ultralytics import YOLO
    YOLO('yolov8n.pt').export(format='ncnn')
    # Then pass model_path='yolov8n_ncnn_model' to YoloV8Detector
"""

from typing import List, Optional

import numpy as np

from interfaces import Detector
from models import BoundingBox, Detection

_PERSON_CLASS = 0


class YoloV8Detector(Detector):

    def __init__(
        self,
        model_path: str = "yolov8n.pt",
        confidence_threshold: float = 0.5,
        device: str = "cpu",
    ):
        """
        model_path:           'yolov8n.pt' auto-downloads on first run.
        confidence_threshold: detections below this score are discarded.
        device:               'cpu' for RPi5. 'cuda' if GPU present.
        """
        try:
            from ultralytics import YOLO
        except ImportError as e:
            raise ImportError(
                "YoloV8Detector requires ultralytics. "
                "Install with: pip install ultralytics"
            ) from e

        self._threshold = confidence_threshold
        self._device = device
        self._model = YOLO(model_path)

        # Cached raw Results from the most recent predict() call.
        # ByteTrackTracker reads this directly — no conversion needed.
        self._last_results: Optional[list] = None

        print(f"[DETECTOR] YoloV8Detector loaded — model={model_path}  "
              f"device={device}  threshold={confidence_threshold}")

    def detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Run YOLOv8n on a single BGR frame.
        Caches raw Results in self.last_results for use by ByteTrackTracker.
        Returns one Detection per person found.
        """
        results = self._model.predict(
            frame,
            classes=[_PERSON_CLASS],
            conf=self._threshold,
            device=self._device,
            verbose=False,
        )

        # Cache the full Results list — ByteTrackTracker uses results[0].boxes
        self._last_results = results

        detections: List[Detection] = []
        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = float(box.conf[0])
                detections.append(Detection(
                    box=BoundingBox(x=x1, y=y1, w=x2 - x1, h=y2 - y1),
                    confidence=round(conf, 4),
                ))

        return detections

    @property
    def last_results(self) -> Optional[list]:
        """
        Raw Ultralytics Results list from the most recent detect() call.
        ByteTrackTracker passes results[0].boxes to BYTETracker.update().
        None until detect() has been called at least once.
        """
        return self._last_results

    @property
    def confidence_threshold(self) -> float:
        return self._threshold
