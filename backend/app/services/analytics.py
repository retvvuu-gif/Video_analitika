from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np

from app.models.schemas import RoiConfig
from app.services.detector import Detection


def _orientation(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a: tuple[float, float], b: tuple[float, float], p: tuple[float, float]) -> bool:
    return (
        min(a[0], b[0]) - 1e-6 <= p[0] <= max(a[0], b[0]) + 1e-6
        and min(a[1], b[1]) - 1e-6 <= p[1] <= max(a[1], b[1]) + 1e-6
    )


def segments_intersect(
    p1: tuple[float, float],
    p2: tuple[float, float],
    q1: tuple[float, float],
    q2: tuple[float, float],
) -> bool:
    o1 = _orientation(p1, p2, q1)
    o2 = _orientation(p1, p2, q2)
    o3 = _orientation(q1, q2, p1)
    o4 = _orientation(q1, q2, p2)

    if (o1 > 0 and o2 < 0 or o1 < 0 and o2 > 0) and (o3 > 0 and o4 < 0 or o3 < 0 and o4 > 0):
        return True
    if abs(o1) < 1e-6 and _on_segment(p1, p2, q1):
        return True
    if abs(o2) < 1e-6 and _on_segment(p1, p2, q2):
        return True
    if abs(o3) < 1e-6 and _on_segment(q1, q2, p1):
        return True
    if abs(o4) < 1e-6 and _on_segment(q1, q2, p2):
        return True
    return False


def line_crossing_direction(
    line_a: tuple[float, float],
    line_b: tuple[float, float],
    prev_pt: tuple[float, float],
    curr_pt: tuple[float, float],
) -> str:
    dx_line = line_b[0] - line_a[0]
    dy_line = line_b[1] - line_a[1]
    dx_move = curr_pt[0] - prev_pt[0]
    dy_move = curr_pt[1] - prev_pt[1]
    cross = dx_line * dy_move - dy_line * dx_move
    return "in" if cross >= 0 else "out"


def point_in_polygon(pt: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    x, y = pt
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        intersects = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-9) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def hex_to_bgr(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.lstrip("#")
    if len(cleaned) != 6:
        return (37, 99, 235)
    r = int(cleaned[0:2], 16)
    g = int(cleaned[2:4], 16)
    b = int(cleaned[4:6], 16)
    return (b, g, r)


@dataclass
class _TrackState:
    track_id: int
    class_key: str
    first_sec: float
    last_sec: float
    frames_seen: int = 0
    max_confidence: float = 0.0
    last_anchor: tuple[float, float] | None = None
    crossed_roi: bool = False
    roi_direction: str | None = None


class VideoAnalyticsTracker:
    """
    Aggregates frame-level detections separately from unique tracked objects and ROI crossings.
    Also renders visual annotations onto video frames.
    """

    def __init__(
        self,
        width: int,
        height: int,
        class_catalog: dict[str, dict[str, Any]],
        selected_classes: list[str],
        enable_tracking: bool,
        roi: RoiConfig | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self.class_catalog = class_catalog
        self.selected_classes = selected_classes
        self.enable_tracking = enable_tracking
        self.roi = roi

        self.roi_points_px: list[tuple[float, float]] = []
        if roi is not None:
            self.roi_points_px = [(p.x * width, p.y * height) for p in roi.points]

        self.frames_processed = 0
        self.total_frame_detections = 0
        self.peak_objects_in_frame = 0
        self.peak_timestamp_sec = 0.0

        self.class_frame_counts: dict[str, int] = defaultdict(int)
        self.class_conf_sum: dict[str, float] = defaultdict(float)

        self.tracks: dict[int, _TrackState] = {}
        self.roi_counted_tracks: set[int] = set()
        self.roi_crossings_in = 0
        self.roi_crossings_out = 0

        # Per-second timeline accumulators
        self._sec_frame_counts: dict[int, list[int]] = defaultdict(list)
        self._sec_class_max: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self._sec_active_tracks: dict[int, set[int]] = defaultdict(set)
        self._sec_roi_cumulative: dict[int, int] = {}

    def update(self, timestamp_sec: float, detections: list[Detection]) -> None:
        self.frames_processed += 1
        frame_count = len(detections)
        self.total_frame_detections += frame_count

        if frame_count > self.peak_objects_in_frame:
            self.peak_objects_in_frame = frame_count
            self.peak_timestamp_sec = round(timestamp_sec, 2)

        sec_bucket = int(timestamp_sec)
        self._sec_frame_counts[sec_bucket].append(frame_count)
        frame_by_class: dict[str, int] = defaultdict(int)

        for det in detections:
            self.class_frame_counts[det.class_key] += 1
            self.class_conf_sum[det.class_key] += det.confidence
            frame_by_class[det.class_key] += 1

            if self.enable_tracking and det.track_id is not None:
                anchor = det.anchor
                self._sec_active_tracks[sec_bucket].add(det.track_id)

                state = self.tracks.get(det.track_id)
                if state is None:
                    state = _TrackState(
                        track_id=det.track_id,
                        class_key=det.class_key,
                        first_sec=round(timestamp_sec, 2),
                        last_sec=round(timestamp_sec, 2),
                        frames_seen=1,
                        max_confidence=det.confidence,
                        last_anchor=anchor,
                    )
                    self.tracks[det.track_id] = state
                    # For zone ROI, check immediately on first appearance too
                    if self.roi is not None and self.roi.type == "zone" and len(self.roi_points_px) >= 3:
                        if point_in_polygon(anchor, self.roi_points_px):
                            self._mark_roi_hit(state, "zone")
                else:
                    prev_anchor = state.last_anchor
                    state.last_sec = round(timestamp_sec, 2)
                    state.frames_seen += 1
                    if det.confidence > state.max_confidence:
                        state.max_confidence = det.confidence
                    state.last_anchor = anchor

                    if self.roi is not None and not state.crossed_roi:
                        if self.roi.type == "line" and len(self.roi_points_px) == 2 and prev_anchor is not None:
                            if segments_intersect(
                                prev_anchor, anchor, self.roi_points_px[0], self.roi_points_px[1]
                            ):
                                direction = line_crossing_direction(
                                    self.roi_points_px[0], self.roi_points_px[1], prev_anchor, anchor
                                )
                                self._mark_roi_hit(state, direction)
                        elif self.roi.type == "zone" and len(self.roi_points_px) >= 3:
                            if point_in_polygon(anchor, self.roi_points_px):
                                self._mark_roi_hit(state, "zone")

        for cls_key, cnt in frame_by_class.items():
            if cnt > self._sec_class_max[sec_bucket][cls_key]:
                self._sec_class_max[sec_bucket][cls_key] = cnt

        if self.enable_tracking and self.roi is not None:
            self._sec_roi_cumulative[sec_bucket] = len(self.roi_counted_tracks)

    def _mark_roi_hit(self, state: _TrackState, direction: str) -> None:
        if state.track_id in self.roi_counted_tracks:
            return
        self.roi_counted_tracks.add(state.track_id)
        state.crossed_roi = True
        state.roi_direction = direction
        if direction == "in":
            self.roi_crossings_in += 1
        elif direction == "out":
            self.roi_crossings_out += 1

    def draw_overlay(self, frame: np.ndarray, detections: list[Detection]) -> np.ndarray:
        canvas = frame.copy()

        # Draw ROI line or zone first so boxes appear crisp above it
        if self.roi is not None and self.roi_points_px:
            pts_int = np.array([(int(x), int(y)) for x, y in self.roi_points_px], dtype=np.int32)
            if self.roi.type == "line" and len(pts_int) == 2:
                cv2.line(canvas, tuple(pts_int[0]), tuple(pts_int[1]), (0, 220, 255), 3, cv2.LINE_AA)
                cv2.circle(canvas, tuple(pts_int[0]), 6, (0, 165, 255), -1)
                cv2.circle(canvas, tuple(pts_int[1]), 6, (0, 165, 255), -1)
            elif self.roi.type == "zone" and len(pts_int) >= 3:
                overlay = canvas.copy()
                cv2.fillPoly(overlay, [pts_int], (0, 220, 255))
                cv2.addWeighted(overlay, 0.22, canvas, 0.78, 0, canvas)
                cv2.polylines(canvas, [pts_int], True, (0, 220, 255), 2, cv2.LINE_AA)

        # Draw detections
        for det in detections:
            meta = self.class_catalog.get(det.class_key, {})
            color = hex_to_bgr(meta.get("color", "#2563EB"))
            x1, y1, x2, y2 = int(det.x1), int(det.y1), int(det.x2), int(det.y2)

            thickness = 2
            if det.track_id is not None and det.track_id in self.roi_counted_tracks:
                thickness = 3

            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness)

            if det.track_id is not None:
                tag = f"#{det.track_id} {det.class_key} {det.confidence:.2f}"
            else:
                tag = f"{det.class_key} {det.confidence:.2f}"

            (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.52, 1)
            label_y = max(y1 - 6, th + 6)
            cv2.rectangle(canvas, (x1, label_y - th - 6), (x1 + tw + 8, label_y + 2), color, -1)
            cv2.putText(
                canvas,
                tag,
                (x1 + 4, label_y - 3),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        # Top-left HUD badge
        hud_lines = [f"Frame objects: {len(detections)}"]
        if self.enable_tracking:
            hud_lines.append(f"Unique tracked: {len(self.tracks)}")
            if self.roi is not None:
                if self.roi.type == "line":
                    hud_lines.append(
                        f"Line total: {len(self.roi_counted_tracks)} (IN:{self.roi_crossings_in} OUT:{self.roi_crossings_out})"
                    )
                else:
                    hud_lines.append(f"Zone unique: {len(self.roi_counted_tracks)}")

        box_h = 18 + 22 * len(hud_lines)
        box_w = 270
        overlay = canvas.copy()
        cv2.rectangle(overlay, (12, 12), (12 + box_w, 12 + box_h), (18, 24, 38), -1)
        cv2.addWeighted(overlay, 0.72, canvas, 0.28, 0, canvas)
        for i, text in enumerate(hud_lines):
            cv2.putText(
                canvas,
                text,
                (22, 34 + i * 22),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.56,
                (245, 248, 255),
                1,
                cv2.LINE_AA,
            )

        return canvas

    def build_stats(self) -> dict[str, Any]:
        avg_per_frame = (
            round(self.total_frame_detections / self.frames_processed, 2)
            if self.frames_processed > 0
            else 0.0
        )

        # Unique counts per class
        unique_by_class: dict[str, int] = defaultdict(int)
        roi_by_class: dict[str, int] = defaultdict(int)
        if self.enable_tracking:
            for tr in self.tracks.values():
                unique_by_class[tr.class_key] += 1
                if tr.crossed_roi:
                    roi_by_class[tr.class_key] += 1

        by_class_list: list[dict[str, Any]] = []
        for cls_key in self.selected_classes:
            meta = self.class_catalog.get(cls_key, {"label": cls_key, "color": "#2563EB"})
            frame_det = self.class_frame_counts.get(cls_key, 0)
            avg_conf = round(self.class_conf_sum[cls_key] / frame_det, 3) if frame_det > 0 else 0.0
            by_class_list.append(
                {
                    "key": cls_key,
                    "label": meta["label"],
                    "color": meta["color"],
                    "frame_detections": frame_det,
                    "unique_tracks": unique_by_class.get(cls_key, 0) if self.enable_tracking else None,
                    "roi_count": (
                        roi_by_class.get(cls_key, 0)
                        if (self.enable_tracking and self.roi is not None)
                        else None
                    ),
                    "avg_confidence": avg_conf,
                }
            )

        by_class_list.sort(key=lambda item: item["frame_detections"], reverse=True)

        timeline: list[dict[str, Any]] = []
        max_sec = max(self._sec_frame_counts.keys(), default=-1)
        last_roi_cum = 0
        for sec in range(max_sec + 1):
            counts = self._sec_frame_counts.get(sec, [])
            avg_det = round(sum(counts) / len(counts)) if counts else 0
            if sec in self._sec_roi_cumulative:
                last_roi_cum = self._sec_roi_cumulative[sec]
            timeline.append(
                {
                    "second": sec,
                    "total_detections": avg_det,
                    "unique_active": len(self._sec_active_tracks.get(sec, set()))
                    if self.enable_tracking
                    else None,
                    "roi_cumulative": last_roi_cum
                    if (self.enable_tracking and self.roi is not None)
                    else None,
                    "by_class": dict(self._sec_class_max.get(sec, {})),
                }
            )

        tracks_list: list[dict[str, Any]] = []
        if self.enable_tracking:
            for tr in sorted(self.tracks.values(), key=lambda t: t.track_id):
                meta = self.class_catalog.get(tr.class_key, {"label": tr.class_key})
                tracks_list.append(
                    {
                        "track_id": tr.track_id,
                        "class_key": tr.class_key,
                        "class_label": meta["label"],
                        "first_sec": tr.first_sec,
                        "last_sec": tr.last_sec,
                        "frames_seen": tr.frames_seen,
                        "max_confidence": round(tr.max_confidence, 3),
                        "crossed_roi": tr.crossed_roi,
                        "roi_direction": tr.roi_direction,
                    }
                )

        return {
            "frames_processed": self.frames_processed,
            "total_frame_detections": self.total_frame_detections,
            "total_unique_tracks": len(self.tracks) if self.enable_tracking else None,
            "roi_unique_count": (
                len(self.roi_counted_tracks) if (self.enable_tracking and self.roi is not None) else None
            ),
            "roi_crossings_in": (
                self.roi_crossings_in
                if (self.enable_tracking and self.roi is not None and self.roi.type == "line")
                else None
            ),
            "roi_crossings_out": (
                self.roi_crossings_out
                if (self.enable_tracking and self.roi is not None and self.roi.type == "line")
                else None
            ),
            "peak_objects_in_frame": self.peak_objects_in_frame,
            "peak_timestamp_sec": self.peak_timestamp_sec,
            "avg_objects_per_frame": avg_per_frame,
            "by_class": by_class_list,
            "timeline": timeline,
            "tracks": tracks_list,
        }
