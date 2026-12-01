"""Ball intelligence: trajectory, possession candidates, ball-player interactions."""
from __future__ import annotations

from typing import Any, Iterable

import cv2
import numpy as np


def ball_observations_from_tracks(tracks: Iterable[dict]) -> list[dict]:
    """Extract ball observations (class_name == sports ball) from track records."""
    out = []
    for t in tracks:
        if t.get("class_name") != "sports ball":
            continue
        b = t["bbox"]
        out.append({
            "frame_number": t["frame_number"],
            "timestamp_seconds": t["timestamp_seconds"],
            "x_min": b["x_min"], "y_min": b["y_min"],
            "x_max": b["x_max"], "y_max": b["y_max"],
            "confidence": t["confidence"],
            "image_width": t["image_width"],
            "image_height": t["image_height"],
            "track_id": t["track_id"],
        })
    return out


def ball_center(obs: dict) -> tuple[float, float]:
    return ((obs["x_min"] + obs["x_max"]) / 2.0, (obs["y_min"] + obs["y_max"]) / 2.0)


def ball_player_interactions(ball_obs: list[dict], player_obs: list[dict], proximity_px: float = 80.0) -> list[dict]:
    """For each ball observation, find nearest player track within proximity; emit interaction candidate."""
    out = []
    by_frame: dict[int, list[dict]] = {}
    for p in player_obs:
        by_frame.setdefault(p["frame_number"], []).append(p)
    for b in ball_obs:
        fn = b["frame_number"]
        bcx, bcy = ball_center(b)
        candidates = by_frame.get(fn, [])
        if not candidates:
            continue
        best = None
        best_dist = None
        for p in candidates:
            pb = p["bbox"]
            pcx = (pb["x_min"] + pb["x_max"]) / 2.0
            pcy = (pb["y_min"] + pb["y_max"]) / 2.0
            dist = ((pcx - bcx) ** 2 + (pcy - bcy) ** 2) ** 0.5
            if best_dist is None or dist < best_dist:
                best_dist = dist
                best = p
        if best is not None and best_dist is not None and best_dist <= proximity_px:
            out.append({
                "frame_number": fn,
                "timestamp_seconds": b["timestamp_seconds"],
                "track_id": best["track_id"],
                "distance_px": round(best_dist, 2),
                "interaction_type": "possession_candidate" if best_dist <= proximity_px / 2 else "proximity",
                "confidence": round(min(b["confidence"], best["confidence"]), 3),
            })
    return out


def team_classification_from_tracks(frames_dir: str | None, track_samples: list[dict]) -> dict[int, str]:
    """Placeholder: assign team labels by simple color clustering on cropped player regions.

    Returns mapping track_id -> team label ('team_a'/'team_b'/'unknown'). Without frames, returns unknown.
    """
    # Without actual frame crops, return unknown for all
    result = {}
    for t in track_samples:
        result[t["track_id"]] = "unknown"
    return result


def extract_dominant_color(image_region: np.ndarray) -> tuple[int, int, int]:
    """Compute mean BGR color of a region (for team clustering)."""
    if image_region is None or image_region.size == 0:
        return (0, 0, 0)
    return tuple(int(x) for x in cv2.mean(image_region)[:3])