from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class HealthResponse(BaseModel):
    status: str
    model: str
    ffmpeg_available: bool
    demo_available: bool


class ClassDefinition(BaseModel):
    id: int
    key: str
    label: str
    color: str


class ClassesConfigResponse(BaseModel):
    default_confidence: float
    default_classes: list[str]
    classes: list[ClassDefinition]


class VideoResponse(BaseModel):
    id: str
    filename: str
    is_demo: bool
    width: int
    height: int
    fps: float
    frame_count: int
    duration_sec: float
    preview_url: str
    created_at: datetime


class NormalizedPoint(BaseModel):
    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)


class RoiConfig(BaseModel):
    type: Literal["line", "zone"]
    name: str = Field(default="Контрольная область", max_length=100)
    points: list[NormalizedPoint]

    @model_validator(mode="after")
    def validate_points_count(self) -> "RoiConfig":
        if self.type == "line" and len(self.points) != 2:
            raise ValueError("Линия подсчёта должна содержать ровно 2 точки.")
        if self.type == "zone" and not (3 <= len(self.points) <= 12):
            raise ValueError("Зона подсчёта должна содержать от 3 до 12 точек.")
        return self


class JobCreateRequest(BaseModel):
    video_id: str
    classes: list[str] = Field(min_length=1)
    confidence: float = Field(default=0.35, ge=0.05, le=0.95)
    enable_tracking: bool = True
    frame_stride: int = Field(default=1, ge=1, le=5)
    roi: RoiConfig | None = None


class JobConfigSnapshot(BaseModel):
    classes: list[str]
    confidence: float
    enable_tracking: bool
    frame_stride: int
    roi: RoiConfig | None = None


class ClassStatItem(BaseModel):
    key: str
    label: str
    color: str
    frame_detections: int
    unique_tracks: int | None = None
    roi_count: int | None = None
    avg_confidence: float


class TimelinePoint(BaseModel):
    second: int
    total_detections: int
    unique_active: int | None = None
    roi_cumulative: int | None = None
    by_class: dict[str, int]


class TrackItem(BaseModel):
    track_id: int
    class_key: str
    class_label: str
    first_sec: float
    last_sec: float
    frames_seen: int
    max_confidence: float
    crossed_roi: bool
    roi_direction: str | None = None


class JobStats(BaseModel):
    frames_processed: int
    total_frame_detections: int
    total_unique_tracks: int | None = None
    roi_unique_count: int | None = None
    roi_crossings_in: int | None = None
    roi_crossings_out: int | None = None
    peak_objects_in_frame: int
    peak_timestamp_sec: float
    avg_objects_per_frame: float
    by_class: list[ClassStatItem]
    timeline: list[TimelinePoint]
    tracks: list[TrackItem]


class VideoMetaResponse(BaseModel):
    width: int
    height: int
    fps: float
    frame_count: int
    duration_sec: float
    preview_url: str
    output_video_url: str | None = None


class JobSummaryResponse(BaseModel):
    id: str
    video_id: str
    filename: str
    is_demo: bool
    status: Literal["queued", "processing", "completed", "failed"]
    progress: int
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    total_frame_detections: int | None = None
    total_unique_tracks: int | None = None
    roi_unique_count: int | None = None
    roi_type: Literal["line", "zone"] | None = None


class JobDetailResponse(BaseModel):
    id: str
    video_id: str
    filename: str
    is_demo: bool
    status: Literal["queued", "processing", "completed", "failed"]
    progress: int
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    processing_time_sec: float | None = None
    processing_fps: float | None = None
    config: JobConfigSnapshot
    video_meta: VideoMetaResponse
    stats: JobStats | None = None
