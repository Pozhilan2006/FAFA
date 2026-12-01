"""Background worker for automatic tagging of events."""
from __future__ import annotations

import logging
from sqlalchemy import delete, select

from ..core.config import settings
from ..database.connection import SessionLocal
from ..database.models import EventTag, MatchEvent, Video
from ..services.tagging import generate_tags_for_events

logger = logging.getLogger(__name__)


def process_tagging(video_id: str) -> dict:
    database = SessionLocal()
    try:
        video = database.get(Video, video_id)
        if not video:
            raise ValueError("Video not found.")
        events = database.scalars(select(MatchEvent).where(MatchEvent.video_id == video_id)).all()
        ev_dicts = [{"id": e.id, "event_type": e.event_type, "confidence": e.confidence,
                     "participants": [p.track_id for p in e.participants]} for e in events]
        tags = generate_tags_for_events(ev_dicts)

        database.execute(delete(EventTag).where(EventTag.video_id == video_id))
        database.commit()
        for t in tags:
            database.add(EventTag(
                video_id=video_id,
                event_id=t["event_id"],
                tag_category=t["category"],
                tag_name=t["name"],
                confidence=t["confidence"],
                source="system",
            ))
        database.commit()
        return {"video_id": video_id, "tags_created": len(tags), "events_tagged": len(events)}
    except Exception as exc:
        logger.exception("Tagging failed for video %s", video_id)
        database.rollback()
        raise
    finally:
        database.close()
