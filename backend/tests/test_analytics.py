from __future__ import annotations

from app.models.schemas import NormalizedPoint, RoiConfig
from app.services.analytics import (
    VideoAnalyticsTracker,
    line_crossing_direction,
    point_in_polygon,
    segments_intersect,
)
from app.services.detector import Detection


CATALOG = {
    "car": {"id": 2, "key": "car", "label": "Автомобиль", "color": "#2563EB"},
    "person": {"id": 0, "key": "person", "label": "Пешеход", "color": "#16A34A"},
}


def test_segments_intersect_and_direction():
    line_a = (0.0, 50.0)
    line_b = (100.0, 50.0)
    assert segments_intersect((50.0, 20.0), (50.0, 80.0), line_a, line_b) is True
    assert segments_intersect((50.0, 10.0), (50.0, 40.0), line_a, line_b) is False
    assert line_crossing_direction(line_a, line_b, (50.0, 20.0), (50.0, 80.0)) == "in"
    assert line_crossing_direction(line_a, line_b, (50.0, 80.0), (50.0, 20.0)) == "out"


def test_point_in_polygon():
    square = [(10.0, 10.0), (90.0, 10.0), (90.0, 90.0), (10.0, 90.0)]
    assert point_in_polygon((50.0, 50.0), square) is True
    assert point_in_polygon((5.0, 5.0), square) is False


def test_tracker_separates_frame_detections_from_unique_tracks_and_line_crossings():
    roi = RoiConfig(
        type="line",
        name="Линия",
        points=[NormalizedPoint(x=0.0, y=0.5), NormalizedPoint(x=1.0, y=0.5)],
    )
    tracker = VideoAnalyticsTracker(
        width=100,
        height=100,
        class_catalog=CATALOG,
        selected_classes=["car", "person"],
        enable_tracking=True,
        roi=roi,
    )

    # Track 1 (car) moves downward across y=50 (3 frames -> 3 frame detections, 1 unique track, 1 crossing)
    tracker.update(0.0, [Detection(40, 10, 60, 30, 2, "car", 0.9, track_id=1)])
    tracker.update(0.5, [Detection(40, 50, 60, 70, 2, "car", 0.8, track_id=1)])
    tracker.update(1.0, [Detection(40, 65, 60, 85, 2, "car", 0.85, track_id=1)])

    # Track 2 (person) stays above line (2 frames -> 2 frame detections, 1 unique track, 0 crossings)
    tracker.update(1.5, [Detection(10, 5, 20, 25, 0, "person", 0.7, track_id=2)])
    tracker.update(2.0, [Detection(12, 6, 22, 26, 0, "person", 0.75, track_id=2)])

    stats = tracker.build_stats()
    assert stats["frames_processed"] == 5
    assert stats["total_frame_detections"] == 5
    assert stats["total_unique_tracks"] == 2
    assert stats["roi_unique_count"] == 1
    assert stats["roi_crossings_in"] == 1
    assert stats["roi_crossings_out"] == 0
    assert len(stats["tracks"]) == 2


def test_tracker_without_tracking_returns_none_for_unique_metrics():
    tracker = VideoAnalyticsTracker(
        width=100,
        height=100,
        class_catalog=CATALOG,
        selected_classes=["car"],
        enable_tracking=False,
        roi=None,
    )
    tracker.update(0.0, [Detection(10, 10, 30, 30, 2, "car", 0.8, track_id=None)])
    tracker.update(0.5, [Detection(15, 10, 35, 30, 2, "car", 0.9, track_id=None)])

    stats = tracker.build_stats()
    assert stats["total_frame_detections"] == 2
    assert stats["total_unique_tracks"] is None
    assert stats["roi_unique_count"] is None
    assert stats["tracks"] == []
