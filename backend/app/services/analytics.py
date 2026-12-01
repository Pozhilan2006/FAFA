"""Football analytics: validated statistics, heatmaps, passing networks."""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any


def compute_summary(events: list[dict], tracks: list[dict], positions: list[dict]) -> dict:
    type_counts = Counter(e.get("event_type") for e in events)
    validated = [e for e in events if e.get("status") == "validated"]
    candidate = [e for e in events if e.get("status") == "candidate"]
    rejected = [e for e in events if e.get("status") == "rejected"]
    per_track: dict[int, dict] = defaultdict(lambda: {"events": 0, "passes": 0, "shots": 0})
    for e in events:
        for p in e.get("participants", []):
            tid = p.get("track_id")
            if tid is None:
                continue
            per_track[tid]["events"] += 1
            if "pass" in (e.get("event_type") or ""):
                per_track[tid]["passes"] += 1
            if "shot" in (e.get("event_type") or ""):
                per_track[tid]["shots"] += 1
    unique_tracks = len({t.get("track_id") for t in tracks if t.get("track_id") is not None})
    return {
        "total_events": len(events),
        "validated_events": len(validated),
        "candidate_events": len(candidate),
        "rejected_events": len(rejected),
        "event_type_counts": dict(type_counts),
        "unique_tracks": unique_tracks,
        "total_track_observations": len(tracks),
        "per_track": {str(k): v for k, v in per_track.items()},
    }


def compute_heatmap(positions: list[dict], bins_x: int = 10, bins_y: int = 7) -> dict:
    """2D histogram of player positions in pitch metres (x_m, y_m)."""
    grid = [[0 for _ in range(bins_x)] for _ in range(bins_y)]
    for p in positions:
        xm, ym = p.get("x_m"), p.get("y_m")
        if xm is None or ym is None:
            continue
        # assume pitch 105x68
        xi = min(bins_x - 1, max(0, int(xm / 105.0 * bins_x)))
        yi = min(bins_y - 1, max(0, int(ym / 68.0 * bins_y)))
        grid[yi][xi] += 1
    return {"bins_x": bins_x, "bins_y": bins_y, "grid": grid, "total_positions": len(positions)}


def compute_passing_network(events: list[dict]) -> dict:
    """Build passing network: edges between passer and receiver from pass events."""
    edges: dict[tuple[int, int], int] = defaultdict(int)
    nodes: set[int] = set()
    for e in events:
        if "pass" not in (e.get("event_type") or ""):
            continue
        parts = e.get("participants", [])
        if len(parts) >= 2:
            a = parts[0].get("track_id")
            b = parts[1].get("track_id")
            if a is not None and b is not None:
                edges[(a, b)] += 1
                nodes.add(a); nodes.add(b)
    return {
        "nodes": sorted(nodes),
        "edges": [{"from": k[0], "to": k[1], "count": v} for k, v in edges.items()],
    }
