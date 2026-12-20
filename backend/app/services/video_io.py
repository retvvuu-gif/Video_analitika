from __future__ import annotations

import logging
import subprocess
from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class VideoMetadata:
    width: int
    height: int
    fps: float
    frame_count: int
    duration_sec: float


def inspect_and_extract_preview(video_path: Path, preview_path: Path) -> VideoMetadata:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError("Не удалось открыть видеофайл. Проверьте формат и целостность файла.")

    try:
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

        if width <= 0 or height <= 0:
            raise ValueError("Видеофайл не содержит корректного видеопотока.")

        if fps <= 0.0 or fps > 240.0:
            fps = 25.0

        preview_frame = None
        read_frames = 0
        target_preview_idx = min(10, max(0, frame_count // 10)) if frame_count > 0 else 0

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if preview_frame is None or read_frames == target_preview_idx:
                preview_frame = frame
            read_frames += 1
            if read_frames > target_preview_idx and frame_count > 0:
                break

        if preview_frame is None:
            raise ValueError("Видеофайл пуст или не удалось прочитать ни одного кадра.")

        if frame_count <= 0:
            frame_count = read_frames
            while cap.read()[0]:
                frame_count += 1

        preview_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(preview_path), preview_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 88])

        duration_sec = round(frame_count / fps, 2) if fps > 0 else 0.0
        return VideoMetadata(
            width=width,
            height=height,
            fps=round(fps, 2),
            frame_count=frame_count,
            duration_sec=duration_sec,
        )
    finally:
        cap.release()


def iter_video_frames(
    video_path: Path, frame_stride: int = 1
) -> Generator[tuple[int, float, np.ndarray], None, None]:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Не удалось открыть видео для обработки: {video_path.name}")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
        if fps <= 0.0 or fps > 240.0:
            fps = 25.0

        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % frame_stride == 0:
                yield idx, idx / fps, frame
            idx += 1
    finally:
        cap.release()


class BrowserVideoWriter:
    """Writes annotated frames via OpenCV and transcodes to browser-safe H.264 MP4 using FFmpeg."""

    def __init__(self, final_output_path: Path, width: int, height: int, fps: float) -> None:
        self.final_output_path = final_output_path
        self.temp_output_path = final_output_path.with_suffix(".raw.mp4")
        self.width = width
        self.height = height
        self.fps = max(1.0, fps)
        self._writer: cv2.VideoWriter | None = None

    def __enter__(self) -> "BrowserVideoWriter":
        self.final_output_path.parent.mkdir(parents=True, exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self._writer = cv2.VideoWriter(
            str(self.temp_output_path), fourcc, self.fps, (self.width, self.height)
        )
        if not self._writer.isOpened():
            raise RuntimeError("Не удалось инициализировать запись выходного видео (OpenCV VideoWriter).")
        return self

    def write(self, frame: np.ndarray) -> None:
        if self._writer is not None:
            self._writer.write(frame)

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._writer is not None:
            self._writer.release()
            self._writer = None

        if exc_type is not None:
            if self.temp_output_path.exists():
                self.temp_output_path.unlink(missing_ok=True)
            return

        ffmpeg_bin = settings.resolve_ffmpeg()
        if ffmpeg_bin:
            cmd = [
                ffmpeg_bin,
                "-y",
                "-i",
                str(self.temp_output_path),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(self.final_output_path),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0 and self.final_output_path.exists():
                self.temp_output_path.unlink(missing_ok=True)
                return
            logger.warning("FFmpeg transcode failed (%s), falling back to raw mp4.", result.stderr[:300])

        if self.temp_output_path.exists():
            self.temp_output_path.replace(self.final_output_path)
