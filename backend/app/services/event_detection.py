"""Football event detection: heuristic candidate generation from tracking + ball intelligence."""
from __future__ import annotations

from typing import Any, Iterable

EVENT_TYPES = ["pass_candidate", "possession_change", "shot_candidate"]


def detect_pass_candidates(ball_obs: list[dict], interactions: list[dict]) -> list[dict]:
    """Pass candidate: ball moves from one player's possession to another's within a time window."""
    out = []
    # group interactions by frame order
    sorted_inter = sorted(interactions, key=lambda x: x["timestamp_seconds"])
    prev = None
    for cur in sorted_inter:
        if prev is not None and cur["track_id"] != prev["track_id"]:
            if cur["timestamp_seconds"] - prev["timestamp_seconds"] <= 5.0:
                out.append({
                    "event_type": "pass_candidate",
                    "start_time": prev["timestamp_seconds"],
                    "end_time": cur["timestamp_seconds"],
                    "confidence": round(min(prev.get("confidence", 0.5), cur.get("confidence", 0.5)), 3),
                    "participants": [prev["track_id"], cur["track_id"]],
                    "evidence": [
                        {"type": "ball_player_interaction", "reference_id": str(prev.get("id", "")), "frame_number": prev["frame_number"], "timestamp_seconds": prev["timestamp_seconds"]},
                        {"type": "ball_player_interaction", "reference_id": str(cur.get("id", "")), "frame_number": cur["frame_number"], "timestamp_seconds": cur["timestamp_seconds"]},
                    ],
                })
        prev = cur
    return out


def detect_possession_changes(interactions: list[dict]) -> list[dict]:
    """Possession change: same as pass candidate but labelled separately; track change."""
    out = []
    sorted_inter = sorted(interactions, key=lambda x: x["timestamp_seconds"])
    prev = None
    for cur in sorted_inter:
        if prev is not None and cur["track_id"] != prev["track_id"]:
            out.append({
                "event_type": "possession_change",
                "start_time": prev["timestamp_seconds"],
                "end_time": cur["timestamp_seconds"],
                "confidence": round(min(prev.get("confidence", 0.5), cur.get("confidence", 0.5)) * 0.9, 3),
                "participants": [prev["track_id"], cur["track_id"]],
                "evidence": [
                    {"type": "ball_player_interaction", "reference_id": str(prev.get("id", "")), "frame_number": prev["frame_number"], "timestamp_seconds": prev["timestamp_seconds"]},
                    {"type": "ball_player_interaction", "reference_id": str(cur.get("id", "")), "frame_number": cur["frame_number"], "timestamp_seconds": cur["timestamp_seconds"]},
                ],
            })
        prev = cur
    return out


def detect_shot_candidates(ball_obs: list[dict], interactions: list[dict]) -> list[dict]:
    """Shot candidate: ball moves rapidly (large displacement between consecutive observations) with a player interaction."""
    out = []
    sorted_obs = sorted(ball_obs, key=lambda x: x["timestamp_seconds"])
    for i in range(1, len(sorted_obs)):
        prev = sorted_obs[i - 1]
        cur = sorted_obs[i]
        dt = cur["timestamp_seconds"] - prev["timestamp_seconds"]
        if dt <= 0:
            continue
        pcx, pcy = (prev["x_min"] + prev["x_max"]) / 2, (prev["y_min"] + prev["y_max"]) / 2
        ccx, ccy = (cur["x_min"] + cur["x_max"]) / 2, (cur["y_min"] + cur["y_max"]) / 2
        speed = ((ccx - pcx) ** 2 + (ccy - pcy) ** 2) ** 0.5 / dt
        if speed > 200:  # px/s threshold, heuristic
            # find nearest interaction
            inter = None
            for it in interactions:
                if abs(it["timestamp_seconds"] - prev["timestamp_seconds"]) < 1.0:
                    inter = it
                    break
            parts = [inter["track_id"]] if inter else []
            out.append({
                "event_type": "shot_candidate",
                "start_time": prev["timestamp_seconds"],
                "end_time": cur["timestamp_seconds"],
                "confidence": round(min(prev.get("confidence", 0.5), cur.get("confidence", 0.5)) * 0.8, 3),
                "participants": parts,
                "evidence": [
                    {"type": "ball_observation", "reference_id": str(prev.get("id", "")), "frame_number": prev["frame_number"], "timestamp_seconds": prev["timestamp_seconds"]},
                    {"type": "ball_observation", "reference_id": str(cur.get("id", "")), "frame_number": cur["frame_number"], "timestamp_seconds": cur["timestamp_seconds"]},
                ],
            })
    return out


def detect_events(ball_obs: list[dict], interactions: list[dict]) -> list[dict]:
    events = []
    events.extend(detect_pass_candidates(ball_obs, interactions))
    events.extend(detect_possession_changes(interactions))
    events.extend(detect_shot_candidates(ball_obs, interactions))
    # sort by start time
    events.sort(key=lambda e: e["start_time"])
    return events
