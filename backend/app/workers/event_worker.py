"""Background worker for event detection over ball intelligence data."""
from __future__ import annotations

import logging
from datetime import datetime
from sqlalchemy import delete, select

from ..core.config import settings
from ..database.connection import SessionLocal
from ..database.models import BallObservation, BallPlayerInteraction, EventEvidence, EventParticipant, MatchEvent, Video
from ..services.event_detection import detect_events

logger = logging.getLogger(__name__)


def process_events(video_id: str) -> dict:
    database = SessionLocal()
    try:
        video = database.get(Video, video_id)
        if not video:
            raise ValueError("Video not found.")
        # load ball observations
        ball_obs = database.scalars(select(BallObservation).where(BallObservation.video_id == video_id).order_by(BallObservation.frame_number)).all()
        interactions = database.scalars(select(BallPlayerInteraction).where(BallPlayerInteraction.video_id == video_id).order_by(BallPlayerInteraction.frame_number)).all()
        ball_dicts = [{"id": b.id, "frame_number": b.frame_number, "timestamp_seconds": b.timestamp_seconds,
                      "x_min": b.x_min, "y_min": b.y_min, "x_max": b.x_max, "y_max": b.y_max,
                      "confidence": b.confidence} for b in ball_obs]
        inter_dicts = [{"id": i.id, "frame_number": i.frame_number, "timestamp_seconds": i.timestamp_seconds,
                        "track_id": i.track_id, "interaction_type": i.interaction_type,
                        "distance_px": i.distance_px, "confidence": i.confidence} for i in interactions]

        events = detect_events(ball_dicts, inter_dicts)

        # cleanup
        database.execute(delete(MatchEvent).where(MatchEvent.video_id == video_id))
        database.commit()

        created = 0
        for ev in events:
            me = MatchEvent(
                video_id=video_id,
                event_type=ev["event_type"],
                status="candidate",
                start_time=ev["start_time"],
                end_time=ev["end_time"],
                confidence=ev["confidence"],
                model_version="heuristic_v1",
            )
            database.add(me)
            database.flush()
            for tid in ev.get("participants", []):
                database.add(EventParticipant(event_id=me.id, track_id=tid, role="primary"))
            for evd in ev.get("evidence", []):
                database.add(EventEvidence(
                    event_id=me.id,
                    evidence_type=evd["type"],
                    reference_id=evd["reference_id"],
                    frame_number=evd.get("frame_number"),
                    timestamp_seconds=evd.get("timestamp_seconds"),
                ))
            created += 1
        database.commit()
        return {"video_id": video_id, "events_created": created, "event_types": list({e["event_type"] for e in events})}
    except Exception as exc:
        logger.exception("Event detection failed for video %s", video_id)
        database.rollback()
        raise
    finally:
        database.close()
