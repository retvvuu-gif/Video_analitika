from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.core.config import BACKEND_DIR, settings


@dataclass(slots=True)
class Detection:
    x1: float
    y1: float
    x2: float
    y2: float
    class_id: int
    class_key: str
    confidence: float
    track_id: int | None = None

    @property
    def anchor(self) -> tuple[float, float]:
        """Bottom-quarter center point works reliably for both vehicles and pedestrians."""
        cx = (self.x1 + self.x2) / 2.0
        cy = self.y1 + 0.75 * (self.y2 - self.y1)
        return (cx, cy)


class YoloObjectDetector:
    """Wrapper around Ultralytics YOLO + ByteTrack with clean per-job tracker reset."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.model_name
        self._model = None

    def _ensure_loaded(self):
        if self._model is None:
            from ultralytics import YOLO

            local_weights = BACKEND_DIR / self.model_name
            model_ref = str(local_weights) if local_weights.exists() else self.model_name
            self._model = YOLO(model_ref)
        return self._model

    def reset_tracker(self) -> None:
        if self._model is not None:
            self._model.predictor = None

    def detect_frame(
        self,
        frame: np.ndarray,
        class_id_to_key: dict[int, str],
        confidence: float,
        enable_tracking: bool = True,
    ) -> list[Detection]:
        model = self._ensure_loaded()
        target_ids = sorted(class_id_to_key.keys())

        if enable_tracking:
            results = model.track(
                frame,
                conf=confidence,
                classes=target_ids,
                persist=True,
                tracker="bytetrack.yaml",
                verbose=False,
            )
        else:
            results = model.predict(
                frame,
                conf=confidence,
                classes=target_ids,
                verbose=False,
            )

        detections: list[Detection] = []
        if not results:
            return detections

        boxes = results[0].boxes
        if boxes is None or len(boxes) == 0:
            return detections

        xyxy_list = boxes.xyxy.cpu().numpy()
        cls_list = boxes.cls.cpu().numpy().astype(int)
        conf_list = boxes.conf.cpu().numpy()
        track_ids = boxes.id.cpu().numpy().astype(int) if (enable_tracking and boxes.id is not None) else None

        for idx in range(len(xyxy_list)):
            cls_id = int(cls_list[idx])
            cls_key = class_id_to_key.get(cls_id)
            if cls_key is None:
                continue
            x1, y1, x2, y2 = [float(v) for v in xyxy_list[idx]]
            tid = int(track_ids[idx]) if track_ids is not None else None
            detections.append(
                Detection(
                    x1=x1,
                    y1=y1,
                    x2=x2,
                    y2=y2,
                    class_id=cls_id,
                    class_key=cls_key,
                    confidence=float(conf_list[idx]),
                    track_id=tid,
                )
            )
        return detections
