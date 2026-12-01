"""Background worker for analytics computation."""
from __future__ import annotations

import logging
from sqlalchemy import select

from ..core.config import settings
from ..database.connection import SessionLocal
from ..database.models import AnalyticsResult, EventParticipant, MatchEvent, PlayerPosition, PlayerTrack, Video
from ..services.analytics import compute_heatmap, compute_passing_network, compute_summary

logger = logging.getLogger(__name__)


def process_analytics(video_id: str) -> dict:
    database = SessionLocal()
    try:
        video = database.get(Video, video_id)
        if not video:
            raise ValueError("Video not found.")
        events = database.scalars(select(MatchEvent).where(MatchEvent.video_id == video_id)).all()
        ev_dicts = []
        for e in events:
            parts = database.scalars(select(EventParticipant).where(EventParticipant.event_id == e.id)).all()
            ev_dicts.append({"id": e.id, "event_type": e.event_type, "status": e.status,
                            "start_time": e.start_time, "end_time": e.end_time, "confidence": e.confidence,
                            "participants": [{"track_id": p.track_id, "global_player_id": p.global_player_id, "role": p.role} for p in parts]})
        positions = database.scalars(select(PlayerPosition).where(PlayerPosition.video_id == video_id)).all()
        pos_dicts = [{"track_id": p.track_id, "x_m": p.x_m, "y_m": p.y_m} for p in positions]
        tracks = database.scalars(select(PlayerTrack).where(PlayerTrack.video_id == video_id)).all()
        track_dicts = [{"track_id": t.track_id} for t in tracks]

        summary = compute_summary(ev_dicts, track_dicts, pos_dicts)
        heatmap = compute_heatmap(pos_dicts)
        network = compute_passing_network(ev_dicts)

        # store
        for rtype, data in [("summary", summary), ("heatmap", heatmap), ("passing_network", network)]:
            database.add(AnalyticsResult(video_id=video_id, result_type=rtype, data=data))
        database.commit()
        return {"video_id": video_id, "results": ["summary", "heatmap", "passing_network"]}
    except Exception as exc:
        logger.exception("Analytics failed for video %s", video_id)
        database.rollback()
        raise
    finally:
        database.close()
