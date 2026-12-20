from __future__ import annotations

import csv
import io
import json
from typing import Any


def build_json_export(job_detail: dict[str, Any]) -> bytes:
    return json.dumps(job_detail, ensure_ascii=False, indent=2, default=str).encode("utf-8")


def build_csv_export(job_detail: dict[str, Any]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")

    stats = job_detail.get("stats") or {}
    writer.writerow(["Отчёт видеоаналитики"])
    writer.writerow(["Задача ID", job_detail.get("id")])
    writer.writerow(["Видеофайл", job_detail.get("filename")])
    writer.writerow(["Обработано кадров", stats.get("frames_processed", 0)])
    writer.writerow(["Обнаружений на кадрах", stats.get("total_frame_detections", 0)])
    writer.writerow(["Уникальных объектов (трекинг)", stats.get("total_unique_tracks", "выключен")])
    writer.writerow(["Уникальных через линию/зону", stats.get("roi_unique_count", "—")])
    writer.writerow(["Скорость обработки (FPS)", job_detail.get("processing_fps", 0)])
    writer.writerow([])

    writer.writerow(["Статистика по классам"])
    writer.writerow(
        ["Ключ", "Класс", "Обнаружения на кадрах", "Уникальные объекты", "Линия/зона", "Средняя уверенность"]
    )
    for row in stats.get("by_class", []):
        writer.writerow(
            [
                row["key"],
                row["label"],
                row["frame_detections"],
                row["unique_tracks"] if row["unique_tracks"] is not None else "—",
                row["roi_count"] if row["roi_count"] is not None else "—",
                row["avg_confidence"],
            ]
        )

    tracks = stats.get("tracks", [])
    if tracks:
        writer.writerow([])
        writer.writerow(["Уникальные треки (ByteTrack)"])
        writer.writerow(
            [
                "Track ID",
                "Класс",
                "Появление (с)",
                "Исчезновение (с)",
                "Кадров",
                "Макс. уверенность",
                "Линия/зона",
                "Направление",
            ]
        )
        for tr in tracks:
            writer.writerow(
                [
                    tr["track_id"],
                    tr["class_label"],
                    tr["first_sec"],
                    tr["last_sec"],
                    tr["frames_seen"],
                    tr["max_confidence"],
                    "Да" if tr["crossed_roi"] else "Нет",
                    tr["roi_direction"] or "—",
                ]
            )

    return ("\ufeff" + buf.getvalue()).encode("utf-8")
