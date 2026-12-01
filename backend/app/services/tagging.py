"""Automatic tagging: generate structured tags from events."""
from __future__ import annotations

from typing import Any

EVENT_TAG_MAP = {
    "pass_candidate": "pass",
    "possession_change": "possession_change",
    "shot_candidate": "shot",
}

CONTEXT_TAGS = ["match"]


def generate_tags_for_event(event: dict) -> list[dict]:
    tags = []
    et = event.get("event_type", "")
    etag = EVENT_TAG_MAP.get(et)
    if etag:
        tags.append({"category": "event", "name": etag, "confidence": event.get("confidence", 1.0)})
    # context tag: candidate status
    tags.append({"category": "context", "name": "candidate", "confidence": 1.0})
    # entity tags from participants
    for p in event.get("participants", []):
        tags.append({"category": "entity", "name": f"track_{p}", "confidence": 1.0})
    tags.append({"category": "entity", "name": "match", "confidence": 1.0})
    return tags


def generate_tags_for_events(events: list[dict]) -> list[dict]:
    out = []
    for ev in events:
        for t in generate_tags_for_event(ev):
            out.append({"event_id": ev["id"], **t})
    return out
