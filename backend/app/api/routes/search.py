"""Structured search over events, tags, and clips."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import ClipAsset, EventParticipant, EventTag, MatchEvent, Video

router = APIRouter(prefix="/search", tags=["search"])


def _get_video(video_id, db):
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found.")
    return v


@router.get("/{video_id}")
def search(
    video_id: str,
    event_type: str | None = Query(None),
    status: str | None = Query(None),
    track_id: int | None = Query(None),
    tag: str | None = Query(None),
    tag_category: str | None = Query(None),
    min_confidence: float | None = Query(None, ge=0.0, le=1.0),
    max_confidence: float | None = Query(None, ge=0.0, le=1.0),
    start_time: float | None = Query(None, ge=0.0),
    end_time: float | None = Query(None, ge=0.0),
    db: Session = Depends(get_db),
):
    _get_video(video_id, db)
    q = select(MatchEvent).where(MatchEvent.video_id == video_id)
    if event_type:
        q = q.where(MatchEvent.event_type == event_type)
    if status:
        q = q.where(MatchEvent.status == status)
    if min_confidence is not None:
        q = q.where(MatchEvent.confidence >= min_confidence)
    if max_confidence is not None:
        q = q.where(MatchEvent.confidence <= max_confidence)
    if start_time is not None:
        q = q.where(MatchEvent.start_time >= start_time)
    if end_time is not None:
        q = q.where(MatchEvent.end_time <= end_time)
    events = db.scalars(q.order_by(MatchEvent.start_time)).all()

    if track_id is not None:
        filtered = []
        for e in events:
            parts = db.scalars(select(EventParticipant).where(EventParticipant.event_id == e.id)).all()
            if any(p.track_id == track_id for p in parts):
                filtered.append(e)
        events = filtered

    if tag or tag_category:
        allowed_event_ids = set()
        tq = select(EventTag).where(EventTag.video_id == video_id)
        if tag:
            tq = tq.where(EventTag.tag_name == tag)
        if tag_category:
            tq = tq.where(EventTag.tag_category == tag_category)
        for t in db.scalars(tq).all():
            if t.event_id:
                allowed_event_ids.add(t.event_id)
        events = [e for e in events if e.id in allowed_event_ids]

    out = []
    for e in events:
        parts = db.scalars(select(EventParticipant).where(EventParticipant.event_id == e.id)).all()
        tags = db.scalars(select(EventTag).where(EventTag.event_id == e.id)).all()
        clip = db.scalar(select(ClipAsset).where(ClipAsset.event_id == e.id))
        out.append({
            "event_id": e.id,
            "event_type": e.event_type,
            "status": e.status,
            "start_time": e.start_time,
            "end_time": e.end_time,
            "confidence": e.confidence,
            "participants": [{"track_id": p.track_id, "global_player_id": p.global_player_id, "role": p.role} for p in parts],
            "tags": [{"category": t.tag_category, "name": t.tag_name} for t in tags],
            "clip_id": clip.id if clip else None,
            "clip_url": f"/api/clips/{video_id}/file/{clip.id}" if clip and clip.status == "completed" else None,
        })
    return {"video_id": video_id, "total": len(out), "results": out}
