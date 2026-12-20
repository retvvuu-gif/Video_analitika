from __future__ import annotations

import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.main import app


def _make_tiny_mp4(tmp_path) -> bytes:
    path = tmp_path / "sample.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (160, 120))
    for i in range(10):
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        cv2.rectangle(frame, (10 + i * 5, 40), (40 + i * 5, 80), (200, 120, 60), -1)
        writer.write(frame)
    writer.release()
    return path.read_bytes()


def test_health_and_classes_config():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert "model" in data

        cls_res = client.get("/api/config/classes")
        assert cls_res.status_code == 200
        cls_data = cls_res.json()
        assert len(cls_data["classes"]) >= 5
        assert "car" in cls_data["default_classes"]


def test_upload_validation_and_preview(tmp_path):
    with TestClient(app) as client:
        bad = client.post(
            "/api/videos/upload",
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )
        assert bad.status_code == 400

        mp4_bytes = _make_tiny_mp4(tmp_path)
        ok = client.post(
            "/api/videos/upload",
            files={"file": ("tiny.mp4", mp4_bytes, "video/mp4")},
        )
        assert ok.status_code == 201
        video = ok.json()
        assert video["width"] == 160
        assert video["height"] == 120
        assert video["frame_count"] >= 1

        preview = client.get(video["preview_url"])
        assert preview.status_code == 200
        assert preview.headers["content-type"] == "image/jpeg"
