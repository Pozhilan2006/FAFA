"""Event detection endpoints."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import EventEvidence, EventParticipant, MatchEvent, Video
from ...workers.event_worker import process_events

router = APIRouter(prefix="/events", tags=["events"])


def _get_video(video_id, db):
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found.")
    return v


@router.post("/{video_id}/detect", status_code=202)
def detect(video_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    background_tasks.add_task(_run, video_id)
    return {"video_id": video_id, "status": "queued"}


def _run(video_id):
    try:
        process_events(video_id)
    except Exception:
        pass


@router.get("/{video_id}")
def list_events(video_id: str, status: str | None = None, event_type: str | None = None, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    q = select(MatchEvent).where(MatchEvent.video_id == video_id)
    if status:
        q = q.where(MatchEvent.status == status)
    if event_type:
        q = q.where(MatchEvent.event_type == event_type)
    rows = db.scalars(q.order_by(MatchEvent.start_time)).all()
    out = []
    for e in rows:
        parts = db.scalars(select(EventParticipant).where(EventParticipant.event_id == e.id)).all()
        evs = db.scalars(select(EventEvidence).where(EventEvidence.event_id == e.id)).all()
        out.append({
            "id": e.id, "event_type": e.event_type, "status": e.status,
            "start_time": e.start_time, "end_time": e.end_time, "confidence": e.confidence,
            "model_version": e.model_version,
            "participants": [{"track_id": p.track_id, "global_player_id": p.global_player_id, "role": p.role} for p in parts],
            "evidence": [{"type": ev.evidence_type, "reference_id": ev.reference_id, "frame_number": ev.frame_number, "timestamp_seconds": ev.timestamp_seconds} for ev in evs],
        })
    return out


@router.patch("/{video_id}/{event_id}/status")
def update_status(video_id: str, event_id: str, status: str, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    e = db.get(MatchEvent, event_id)
    if not e or e.video_id != video_id:
        raise HTTPException(404, "Event not found.")
    if status not in ("candidate", "validated", "rejected"):
        raise HTTPException(400, "Invalid status.")
    e.status = status
    db.commit()
    return {"id": e.id, "status": e.status}
