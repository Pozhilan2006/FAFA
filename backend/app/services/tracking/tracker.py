"""Ultralytics ByteTrack-based multi-object tracking over extracted frames."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Iterable

import cv2

TARGET_CLASS_NAMES = {"person", "sports ball"}


def load_frame_image(frame) -> tuple[Any, str]:
    path = Path(frame.processed_frame_path or frame.original_frame_path)
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError(f"Unreadable frame image: {path}")
    return image, str(path)


def run_tracking_on_frames(
    model: Any,
    frames: Iterable,
    confidence_threshold: float,
    batch_size: int = 4,
    device: str | None = None,
) -> dict[str, Any]:
    frames = list(frames)
    total = len(frames)
    started = time.perf_counter()
    per_frame: list[dict[str, Any]] = []
    processed = 0
    failed = 0
    total_tracks = 0
    unique_ids: set[int] = set()
    for frame in frames:
        try:
            image, image_path = load_frame_image(frame)
        except Exception as exc:
            failed += 1
            per_frame.append({"frame": frame, "error": str(exc), "tracks": [], "image_path": None})
            continue
        try:
            predict_kwargs = {"conf": confidence_threshold, "verbose": False, "persist": True}
            if device:
                predict_kwargs["device"] = device
            results = list(model.track([image], **predict_kwargs))
        except Exception as exc:
            failed += 1
            per_frame.append({"frame": frame, "error": f"Tracking error: {exc}", "tracks": [], "image_path": image_path})
            continue
        result = results[0] if results else None
        tracks = []
        if result is not None and result.boxes is not None and getattr(result.boxes, "id", None) is not None:
            names = getattr(result, "names", None) or {}
            if isinstance(names, list):
                names = {i: str(n) for i, n in enumerate(names)}
            orig_shape = getattr(result, "orig_shape", None) or (int(frame.original_height), int(frame.original_width))
            inf_h, inf_w = int(orig_shape[0]), int(orig_shape[1])
            try:
                xyxy_list = result.boxes.xyxy.detach().cpu().tolist()
                conf_list = result.boxes.conf.detach().cpu().tolist()
                cls_list = result.boxes.cls.detach().cpu().tolist()
                id_list = result.boxes.id.detach().cpu().tolist()
            except Exception:
                xyxy_list = result.boxes.xyxy.tolist()
                conf_list = result.boxes.conf.tolist()
                cls_list = result.boxes.cls.tolist()
                id_list = result.boxes.id.tolist()
            for coords, conf, cls_id, tid in zip(xyxy_list, conf_list, cls_list, id_list):
                class_id = int(cls_id)
                class_name = str(names.get(class_id, class_id))
                if class_name not in TARGET_CLASS_NAMES:
                    continue
                confidence = float(conf)
                if confidence < confidence_threshold:
                    continue
                x1, y1, x2, y2 = (float(coords[0]), float(coords[1]), float(coords[2]), float(coords[3]))
                sx = (frame.original_width / inf_w) if inf_w else 1.0
                sy = (frame.original_height / inf_h) if inf_h else 1.0
                ox1 = max(0.0, min(float(frame.original_width), x1 * sx))
                oy1 = max(0.0, min(float(frame.original_height), y1 * sy))
                ox2 = max(0.0, min(float(frame.original_width), x2 * sx))
                oy2 = max(0.0, min(float(frame.original_height), y2 * sy))
                if ox2 < ox1: ox1, ox2 = ox2, ox1
                if oy2 < oy1: oy1, oy2 = oy2, oy1
                track_id = int(tid)
                unique_ids.add(track_id)
                tracks.append({
                    "frame_number": int(frame.frame_number),
                    "timestamp_seconds": float(frame.timestamp_seconds),
                    "track_id": track_id,
                    "class_id": class_id,
                    "class_name": class_name,
                    "confidence": confidence,
                    "x_min": ox1, "y_min": oy1, "x_max": ox2, "y_max": oy2,
                    "image_width": int(frame.original_width),
                    "image_height": int(frame.original_height),
                })
        processed += 1
        total_tracks += len(tracks)
        per_frame.append({"frame": frame, "error": None, "tracks": tracks, "image_path": image_path})
    elapsed = max(time.perf_counter() - started, 1e-9)
    return {
        "results": per_frame,
        "processed_frames": processed,
        "failed_frames": failed,
        "total_tracks": total_tracks,
        "unique_track_ids": len(unique_ids),
        "unique_ids": unique_ids,
        "inference_seconds": elapsed,
        "frames_per_second": (processed / elapsed) if elapsed > 0 else 0.0,
        "avg_seconds_per_frame": (elapsed / processed) if processed else None,
    }