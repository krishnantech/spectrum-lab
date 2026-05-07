"""
Implementation: YoloV8Detector

Person detection using YOLOv8n via the Ultralytics package.

    pip install ultralytics

YOLOv8n is the nano variant — the smallest and fastest in the YOLOv8
family, designed for edge devices. On RPi5 with INT8 quantization it
runs at approximately 15–25ms per frame, making 10fps comfortably
achievable while leaving headroom for tracking and Re-ID.

Model download:
    Weights (~6MB) are downloaded automatically on first instantiation
    and cached in ~/.cache/ultralytics/. Subsequent runs use the cache.

Only persons are returned (COCO class 0). All other detected classes
are discarded — the pipeline only needs to track people.

Export for faster inference on RPi5 (optional, run once):
    from ultralytics import YOLO
    model = YOLO('yolov8n.pt')
    model.export(format='ncnn')   # produces yolov8n_ncnn_model/
    # Then pass model_path='yolov8n_ncnn_model' to YoloV8Detector
"""

from typing import List

import numpy as np

from interfaces import Detector
from models import BoundingBox, Detection

# COCO class index for 'person'
_PERSON_CLASS = 0


class YoloV8Detector(Detector):

    def __init__(
        self,
        model_path: str = "yolov8n.pt",
        confidence_threshold: float = 0.5,
        device: str = "cpu",
    ):
        """
        model_path:           'yolov8n.pt' downloads automatically.
                              Pass path to exported NCNN model for faster
                              inference on RPi5 (see module docstring).
        confidence_threshold: detections below this score are discarded.
        device:               'cpu' for RPi5. Use 'cuda' if a GPU is present.
        """
        try:
            from ultralytics import YOLO
        except ImportError as e:
            raise ImportError(
                "YoloV8Detector requires ultralytics. "
                "Install with: pip install ultralytics"
            ) from e

        self._threshold = confidence_threshold
        self._model = YOLO(model_path)
        self._device = device
        print(f"[DETECTOR] YOLOv8 loaded — model={model_path}  "
              f"device={device}  threshold={confidence_threshold}")

    def detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Run YOLOv8n on a single BGR frame and return all person detections.
        Non-person classes are filtered out before returning.
        """
        # Ultralytics expects BGR numpy array — matches OpenCV convention
        results = self._model(
            frame,
            classes=[_PERSON_CLASS],   # only detect persons
            conf=self._threshold,
            device=self._device,
            verbose=False,             # suppress per-frame console output
        )

        detections: List[Detection] = []
        for result in results:
            for box in result.boxes:
                # xyxy: tensor of shape (1, 4) — [x1, y1, x2, y2]
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = float(box.conf[0])
                detections.append(Detection(
                    box=BoundingBox(
                        x=x1,
                        y=y1,
                        w=x2 - x1,
                        h=y2 - y1,
                    ),
                    confidence=round(conf, 4),
                ))

        return detections

    @property
    def confidence_threshold(self) -> float:
        return self._threshold
