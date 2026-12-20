from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="VA_", env_file=".env", extra="ignore")

    app_title: str = "РЎРµСЂРІРёСЃ РІРёРґРµРѕР°РЅР°Р»РёС‚РёРєРё API"
    app_version: str = "1.0.0"

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'video_analytics.db').as_posix()}"
    model_name: str = "yolo11n.pt"
    classes_config_path: Path = BACKEND_DIR / "config" / "classes.json"

    storage_dir: Path = BACKEND_DIR / "storage"
    uploads_dir: Path = BACKEND_DIR / "storage" / "uploads"
    outputs_dir: Path = BACKEND_DIR / "storage" / "outputs"
    previews_dir: Path = BACKEND_DIR / "storage" / "previews"
    demo_video_path: Path = PROJECT_ROOT / "demo" / "traffic_demo.mp4"

    max_upload_size_mb: int = 200
    allowed_extensions: tuple[str, ...] = (".mp4", ".avi", ".mov", ".mkv", ".webm")
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000", "*"]
    ffmpeg_path: str | None = None

    def ensure_dirs(self) -> None:
        for directory in (self.storage_dir, self.uploads_dir, self.outputs_dir, self.previews_dir):
            directory.mkdir(parents=True, exist_ok=True)

    def resolve_ffmpeg(self) -> str | None:
        if self.ffmpeg_path and Path(self.ffmpeg_path).exists():
            return self.ffmpeg_path
        return shutil.which("ffmpeg")


settings = Settings()
settings.ensure_dirs()


def load_classes_config() -> dict[str, Any]:
    with open(settings.classes_config_path, "r", encoding="utf-8") as fp:
        return json.load(fp)
