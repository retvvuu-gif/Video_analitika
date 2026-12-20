# API-контракт сервиса видеоаналитики (Задание 5.6)

Базовый URL локального бэкенда: `http://localhost:8000`
Локальный фронтенд (Nuxt 4 SPA): `http://localhost:3000` (настройка через `NUXT_PUBLIC_API_BASE`, по умолчанию `http://localhost:8000`).

---

## 1. Проверка состояния
`GET /api/health`

```json
{
  "status": "ok",
  "model": "yolo11n.pt",
  "ffmpeg_available": true,
  "demo_available": true
}
```

---

## 2. Справочник классов объектов
`GET /api/config/classes`

```json
{
  "default_confidence": 0.35,
  "default_classes": ["car", "truck", "bus", "motorcycle", "person", "bicycle"],
  "classes": [
    { "id": 2, "key": "car", "label": "Автомобиль", "color": "#2563EB" },
    { "id": 7, "key": "truck", "label": "Грузовик", "color": "#D97706" },
    { "id": 5, "key": "bus", "label": "Автобус", "color": "#7C3AED" },
    { "id": 3, "key": "motorcycle", "label": "Мотоцикл", "color": "#DB2777" },
    { "id": 0, "key": "person", "label": "Пешеход", "color": "#16A34A" },
    { "id": 1, "key": "bicycle", "label": "Велосипед", "color": "#0891B2" },
    { "id": 9, "key": "traffic_light", "label": "Светофор", "color": "#DC2626" }
  ]
}
```

---

## 3. Загрузка видео и демо-видео

### Загрузить пользовательский файл
`POST /api/videos/upload`
- Content-Type: `multipart/form-data`, поле `file`
- Форматы: `.mp4`, `.avi`, `.mov`, `.mkv`, `.webm` (до 200 МБ)

### Загрузить встроенное демо-видео
`POST /api/videos/demo` (без тела)

### Ответ (201 Created / 200 OK)
```json
{
  "id": "uuid",
  "filename": "traffic_demo.mp4",
  "is_demo": true,
  "width": 1280,
  "height": 720,
  "fps": 25.0,
  "frame_count": 375,
  "duration_sec": 15.0,
  "preview_url": "/api/videos/{id}/preview",
  "created_at": "2026-12-20T14:00:00Z"
}
```

### Получить превью-кадр (для рисования линии/зоны)
`GET /api/videos/{video_id}/preview` -> `image/jpeg`

---

## 4. Запуск и просмотр задач анализа

### Запустить задачу анализа
`POST /api/jobs`

```json
{
  "video_id": "uuid",
  "classes": ["car", "truck", "bus", "person"],
  "confidence": 0.35,
  "enable_tracking": true,
  "frame_stride": 1,
  "roi": {
    "type": "line",
    "name": "Контрольная линия",
    "points": [
      { "x": 0.1, "y": 0.6 },
      { "x": 0.9, "y": 0.6 }
    ]
  }
}
```

Правила для `roi`:
- `roi` может быть `null` (анализ без линии/зоны).
- `type`: `"line"` (ровно 2 точки) или `"zone"` (от 3 до 12 точек полигона).
- Координаты `x`, `y` нормализованы в диапазоне `[0.0, 1.0]` относительно ширины и высоты кадра.
- `frame_stride`: целое `1..5` (1 — каждый кадр, 2 — каждый второй кадр для ускорения на CPU).

### Список задач (история)
`GET /api/jobs` -> массив `JobSummary`:
```json
[
  {
    "id": "uuid",
    "video_id": "uuid",
    "filename": "traffic_demo.mp4",
    "is_demo": true,
    "status": "completed",
    "progress": 100,
    "error_message": null,
    "created_at": "2026-12-20T14:05:00Z",
    "completed_at": "2026-12-20T14:05:18Z",
    "total_frame_detections": 2140,
    "total_unique_tracks": 28,
    "roi_unique_count": 19,
    "roi_type": "line"
  }
]
```

### Детали задачи и статистика
`GET /api/jobs/{job_id}` -> `JobDetail`:
```json
{
  "id": "uuid",
  "video_id": "uuid",
  "filename": "traffic_demo.mp4",
  "is_demo": true,
  "status": "completed",
  "progress": 100,
  "error_message": null,
  "created_at": "2026-12-20T14:05:00Z",
  "started_at": "2026-12-20T14:05:01Z",
  "completed_at": "2026-12-20T14:05:18Z",
  "processing_time_sec": 17.2,
  "processing_fps": 21.8,
  "config": {
    "classes": ["car", "truck", "bus", "person"],
    "confidence": 0.35,
    "enable_tracking": true,
    "frame_stride": 1,
    "roi": {
      "type": "line",
      "name": "Контрольная линия",
      "points": [
        { "x": 0.1, "y": 0.6 },
        { "x": 0.9, "y": 0.6 }
      ]
    }
  },
  "video_meta": {
    "width": 1280,
    "height": 720,
    "fps": 25.0,
    "frame_count": 375,
    "duration_sec": 15.0,
    "preview_url": "/api/videos/{video_id}/preview",
    "output_video_url": "/api/jobs/{job_id}/video"
  },
  "stats": {
    "frames_processed": 375,
    "total_frame_detections": 2140,
    "total_unique_tracks": 28,
    "roi_unique_count": 19,
    "roi_crossings_in": 11,
    "roi_crossings_out": 8,
    "peak_objects_in_frame": 12,
    "peak_timestamp_sec": 7.4,
    "avg_objects_per_frame": 5.71,
    "by_class": [
      {
        "key": "car",
        "label": "Автомобиль",
        "color": "#2563EB",
        "frame_detections": 1650,
        "unique_tracks": 21,
        "roi_count": 15,
        "avg_confidence": 0.78
      }
    ],
    "timeline": [
      {
        "second": 0,
        "total_detections": 5,
        "unique_active": 5,
        "roi_cumulative": 0,
        "by_class": { "car": 4, "person": 1 }
      }
    ],
    "tracks": [
      {
        "track_id": 1,
        "class_key": "car",
        "class_label": "Автомобиль",
        "first_sec": 0.2,
        "last_sec": 6.8,
        "frames_seen": 140,
        "max_confidence": 0.89,
        "crossed_roi": true,
        "roi_direction": "in"
      }
    ]
  }
}
```

Статусы `status`: `"queued" | "processing" | "completed" | "failed"`.
Если `enable_tracking` равен `false`, поля `total_unique_tracks`, `roi_unique_count`, `roi_crossings_in`, `roi_crossings_out`, `unique_tracks` и `tracks` заполняются как `null` / `[]` (интерфейс явно показывает, что трекинг выключен).

### Размеченное видео
`GET /api/jobs/{job_id}/video` -> `video/mp4` (H.264, с поддержкой Range).

### Экспорт отчёта
`GET /api/jobs/{job_id}/export?format=json` -> скачивание JSON
`GET /api/jobs/{job_id}/export?format=csv` -> скачивание CSV (UTF-8 BOM для Excel)

### Удаление задачи
`DELETE /api/jobs/{job_id}` -> `204 No Content`
