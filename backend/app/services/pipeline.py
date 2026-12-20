from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import load_classes_config, settings
from app.core.database import SessionLocal
from app.models.db_models import AnalysisJobRecord, VideoRecord
from app.models.schemas import JobConfigSnapshot
from app.services.analytics import VideoAnalyticsTracker
from app.services.detector import YoloObjectDetector
from app.services.video_io import BrowserVideoWriter, iter_video_frames

logger = logging.getLogger(__name__)

# Single-worker pool avoids CPU oversubscription while keeping jobs responsive
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="va-worker")
_detector = YoloObjectDetector()


def submit_analysis_job(job_id: str) -> None:
    _executor.submit(_run_job_sync, job_id)


def _run_job_sync(job_id: str) -> None:
    db = SessionLocal()
    try:
        job = db.get(AnalysisJobRecord, job_id)
        if job is None:
            return
        video = db.get(VideoRecord, job.video_id)
        if video is None:
            job.status = "failed"
            job.error_message = "Исходное видео не найдено в базе данных."
            db.commit()
            return

        job.status = "processing"
        job.progress = 1
        job.started_at = datetime.now(timezone.utc)
        db.commit()

        config = JobConfigSnapshot.model_validate_json(job.config_json)
        classes_cfg = load_classes_config()
        class_catalog = {item["key"]: item for item in classes_cfg["classes"]}
        class_id_to_key = {
            item["id"]: item["key"]
            for item in classes_cfg["classes"]
            if item["key"] in config.classes
        }

        if not class_id_to_key:
            raise ValueError("Не выбран ни один поддерживаемый класс объектов.")

        video_path = Path(video.file_path)
        if not video_path.exists():
            raise FileNotFoundError("Файл исходного видео отсутствует на диске.")

        output_path = settings.outputs_dir / f"{job.id}.mp4"
        expected_frames = max(1, (video.frame_count + config.frame_stride - 1) // config.frame_stride)
        effective_fps = max(1.0, video.fps / config.frame_stride)

        tracker = VideoAnalyticsTracker(
            width=video.width,
            height=video.height,
            class_catalog=class_catalog,
            selected_classes=config.classes,
            enable_tracking=config.enable_tracking,
            roi=config.roi,
        )

        _detector.reset_tracker()
        t_start = time.perf_counter()
        last_reported_progress = 1

        with BrowserVideoWriter(output_path, video.width, video.height, effective_fps) as writer:
            processed = 0
            for _, timestamp_sec, frame in iter_video_frames(video_path, config.frame_stride):
                detections = _detector.detect_frame(
                    frame=frame,
                    class_id_to_key=class_id_to_key,
                    confidence=config.confidence,
                    enable_tracking=config.enable_tracking,
                )
                tracker.update(timestamp_sec, detections)
                annotated = tracker.draw_overlay(frame, detections)
                writer.write(annotated)

                processed += 1
                pct = min(95, max(1, int((processed / expected_frames) * 95)))
                if pct >= last_reported_progress + 4:
                    job.progress = pct
                    db.commit()
                    last_reported_progress = pct

        elapsed = max(0.01, time.perf_counter() - t_start)
        stats = tracker.build_stats()

        job.status = "completed"
        job.progress = 100
        job.output_video_path = str(output_path)
        job.stats_json = json.dumps(stats, ensure_ascii=False)
        job.processing_time_sec = round(elapsed, 2)
        job.processing_fps = round(stats["frames_processed"] / elapsed, 2)
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        logger.exception("Analysis job %s failed", job_id)
        db.rollback()
        job = db.get(AnalysisJobRecord, job_id)
        if job is not None:
            job.status = "failed"
            job.error_message = str(exc)
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()
