"""Player identity hypotheses: team classification, jersey number (placeholder), re-ID hooks."""
from __future__ import annotations

from typing import Any, Iterable


def build_identity_hypotheses(tracks: Iterable[dict], team_labels: dict[int, str] | None = None) -> list[dict]:
    """Build identity hypothesis records from track observations.

    track_id is temporary; global_player_id remains None until resolved by future re-ID/roster matching.
    """
    team_labels = team_labels or {}
    seen: set[int] = set()
    out = []
    for t in tracks:
        tid = t["track_id"]
        if tid in seen:
            continue
        seen.add(tid)
        out.append({
            "track_id": tid,
            "global_player_id": None,
            "team_label": team_labels.get(tid, "unknown"),
            "jersey_number": None,
            "confidence": 0.0,
            "method": "color_cluster_placeholder",
            "evidence": {"class_name": t.get("class_name"), "first_frame": t.get("frame_number")},
        })
    return out