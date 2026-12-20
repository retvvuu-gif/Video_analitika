from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import load_classes_config, settings
from app.core.database import get_db
from app.models.db_models import AnalysisJobRecord, VideoRecord
from app.models.schemas import (
    ClassesConfigResponse,
    HealthResponse,
    JobConfigSnapshot,
    JobCreateRequest,
    JobDetailResponse,
    JobStats,
    JobSummaryResponse,
    VideoMetaResponse,
    VideoResponse,
)
from app.services.exporter import build_csv_export, build_json_export
from app.services.pipeline import submit_analysis_job
from app.services.video_io import inspect_and_extract_preview

router = APIRouter(prefix="/api", tags=["video-analytics"])


def _to_video_response(video: VideoRecord) -> VideoResponse:
    return VideoResponse(
        id=video.id,
        filename=video.filename,
        is_demo=video.is_demo,
        width=video.width,
        height=video.height,
        fps=video.fps,
        frame_count=video.frame_count,
        duration_sec=video.duration_sec,
        preview_url=f"/api/videos/{video.id}/preview",
        created_at=video.created_at,
    )


def _to_job_summary(job: AnalysisJobRecord) -> JobSummaryResponse:
    config = JobConfigSnapshot.model_validate_json(job.config_json)
    stats = json.loads(job.stats_json) if job.stats_json else None
    return JobSummaryResponse(
        id=job.id,
        video_id=job.video_id,
        filename=job.video.filename,
        is_demo=job.video.is_demo,
        status=job.status,  # type: ignore[arg-type]
        progress=job.progress,
        error_message=job.error_message,
        created_at=job.created_at,
        completed_at=job.completed_at,
        total_frame_detections=stats.get("total_frame_detections") if stats else None,
        total_unique_tracks=stats.get("total_unique_tracks") if stats else None,
        roi_unique_count=stats.get("roi_unique_count") if stats else None,
        roi_type=config.roi.type if config.roi else None,
    )


def _to_job_detail(job: AnalysisJobRecord) -> JobDetailResponse:
    config = JobConfigSnapshot.model_validate_json(job.config_json)
    stats = JobStats.model_validate_json(job.stats_json) if job.stats_json else None
    has_output = bool(job.output_video_path and Path(job.output_video_path).exists())
    return JobDetailResponse(
        id=job.id,
        video_id=job.video_id,
        filename=job.video.filename,
        is_demo=job.video.is_demo,
        status=job.status,  # type: ignore[arg-type]
        progress=job.progress,
        error_message=job.error_message,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        processing_time_sec=job.processing_time_sec,
        processing_fps=job.processing_fps,
        config=config,
        video_meta=VideoMetaResponse(
            width=job.video.width,
            height=job.video.height,
            fps=job.video.fps,
            frame_count=job.video.frame_count,
            duration_sec=job.video.duration_sec,
            preview_url=f"/api/videos/{job.video.id}/preview",
            output_video_url=f"/api/jobs/{job.id}/video" if has_output else None,
        ),
        stats=stats,
    )


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        model=settings.model_name,
        ffmpeg_available=settings.resolve_ffmpeg() is not None,
        demo_available=settings.demo_video_path.exists(),
    )


@router.get("/config/classes", response_model=ClassesConfigResponse)
def get_classes_config() -> ClassesConfigResponse:
    return ClassesConfigResponse.model_validate(load_classes_config())


@router.post("/videos/upload", response_model=VideoResponse, status_code=status.HTTP_201_CREATED)
def upload_video(file: UploadFile = File(...), db: Session = Depends(get_db)) -> VideoResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Не указано имя файла.")

    ext = Path(file.filename).suffix.lower()
    if ext not in settings.allowed_extensions:
        allowed = ", ".join(settings.allowed_extensions)
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемый формат файла '{ext}'. Допустимые форматы: {allowed}.",
        )

    video_id = str(uuid.uuid4())
    dest_path = settings.uploads_dir / f"{video_id}{ext}"
    preview_path = settings.previews_dir / f"{video_id}.jpg"
    max_bytes = settings.max_upload_size_mb * 1024 * 1024

    total_written = 0
    try:
        with open(dest_path, "wb") as out_fp:
            while True:
                chunk = file.file.read(1024 * 1024)
                if not chunk:
                    break
                total_written += len(chunk)
                if total_written > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"Файл слишком большой. Максимальный размер: {settings.max_upload_size_mb} МБ.",
                    )
                out_fp.write(chunk)

        if total_written == 0:
            raise HTTPException(status_code=400, detail="Загруженный файл пустой.")

        meta = inspect_and_extract_preview(dest_path, preview_path)
    except HTTPException:
        dest_path.unlink(missing_ok=True)
        preview_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        dest_path.unlink(missing_ok=True)
        preview_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    record = VideoRecord(
        id=video_id,
        filename=Path(file.filename).name,
        file_path=str(dest_path),
        preview_path=str(preview_path),
        is_demo=False,
        width=meta.width,
        height=meta.height,
        fps=meta.fps,
        frame_count=meta.frame_count,
        duration_sec=meta.duration_sec,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _to_video_response(record)


@router.post("/videos/demo", response_model=VideoResponse)
def load_demo_video(db: Session = Depends(get_db)) -> VideoResponse:
    demo_path = settings.demo_video_path
    if not demo_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Демо-видео не найдено в папке demo/traffic_demo.mp4.",
        )

    existing = db.scalar(
        select(VideoRecord).where(VideoRecord.is_demo.is_(True)).order_by(desc(VideoRecord.created_at))
    )
    if existing and Path(existing.file_path).exists() and Path(existing.preview_path).exists():
        return _to_video_response(existing)

    video_id = str(uuid.uuid4())
    dest_path = settings.uploads_dir / f"{video_id}{demo_path.suffix.lower()}"
    preview_path = settings.previews_dir / f"{video_id}.jpg"
    shutil.copy2(demo_path, dest_path)

    try:
        meta = inspect_and_extract_preview(dest_path, preview_path)
    except Exception as exc:
        dest_path.unlink(missing_ok=True)
        preview_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Ошибка чтения демо-видео: {exc}") from exc

    record = VideoRecord(
        id=video_id,
        filename=demo_path.name,
        file_path=str(dest_path),
        preview_path=str(preview_path),
        is_demo=True,
        width=meta.width,
        height=meta.height,
        fps=meta.fps,
        frame_count=meta.frame_count,
        duration_sec=meta.duration_sec,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _to_video_response(record)


@router.get("/videos/{video_id}/preview")
def get_video_preview(video_id: str, db: Session = Depends(get_db)):
    video = db.get(VideoRecord, video_id)
    if video is None or not Path(video.preview_path).exists():
        raise HTTPException(status_code=404, detail="Превью видео не найдено.")
    return FileResponse(video.preview_path, media_type="image/jpeg")


@router.post("/jobs", response_model=JobSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_job(payload: JobCreateRequest, db: Session = Depends(get_db)) -> JobSummaryResponse:
    video = db.get(VideoRecord, payload.video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Видео не найдено. Сначала загрузите ролик.")

    classes_cfg = load_classes_config()
    valid_keys = {item["key"] for item in classes_cfg["classes"]}
    unknown = [k for k in payload.classes if k not in valid_keys]
    if unknown:
        raise HTTPException(
            status_code=400,
            detail=f"Неизвестные классы объектов: {', '.join(unknown)}.",
        )

    config_snapshot = JobConfigSnapshot(
        classes=payload.classes,
        confidence=payload.confidence,
        enable_tracking=payload.enable_tracking,
        frame_stride=payload.frame_stride,
        roi=payload.roi,
    )

    job = AnalysisJobRecord(
        id=str(uuid.uuid4()),
        video_id=video.id,
        status="queued",
        progress=0,
        config_json=config_snapshot.model_dump_json(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    submit_analysis_job(job.id)
    return _to_job_summary(job)


@router.get("/jobs", response_model=list[JobSummaryResponse])
def list_jobs(db: Session = Depends(get_db)) -> list[JobSummaryResponse]:
    jobs = db.scalars(select(AnalysisJobRecord).order_by(desc(AnalysisJobRecord.created_at))).all()
    return [_to_job_summary(job) for job in jobs]


@router.get("/jobs/{job_id}", response_model=JobDetailResponse)
def get_job_detail(job_id: str, db: Session = Depends(get_db)) -> JobDetailResponse:
    job = db.get(AnalysisJobRecord, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Задача анализа не найдена.")
    return _to_job_detail(job)


@router.get("/jobs/{job_id}/video")
def get_job_video(job_id: str, db: Session = Depends(get_db)):
    job = db.get(AnalysisJobRecord, job_id)
    if job is None or not job.output_video_path:
        raise HTTPException(status_code=404, detail="Обработанное видео пока не готово.")
    output_path = Path(job.output_video_path)
    if not output_path.exists():
        raise HTTPException(status_code=404, detail="Файл обработанного видео не найден на диске.")
    return FileResponse(output_path, media_type="video/mp4", filename=f"analyzed_{job.video.filename}")


@router.get("/jobs/{job_id}/export")
def export_job_report(
    job_id: str,
    format: str = Query(default="json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
):
    job = db.get(AnalysisJobRecord, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Задача анализа не найдена.")
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Экспорт доступен только для завершённой задачи.")

    detail = _to_job_detail(job).model_dump(mode="json")
    if format == "csv":
        content = build_csv_export(detail)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="report_{job_id[:8]}.csv"'},
        )
    content = build_json_export(detail)
    return Response(
        content=content,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="report_{job_id[:8]}.json"'},
    )


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: str, db: Session = Depends(get_db)) -> Response:
    job = db.get(AnalysisJobRecord, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Задача анализа не найдена.")
    if job.output_video_path:
        Path(job.output_video_path).unlink(missing_ok=True)
    db.delete(job)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
