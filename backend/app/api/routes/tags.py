"""Event tagging endpoints."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import EventTag, Video
from ...workers.tagging_worker import process_tagging

router = APIRouter(prefix="/tags", tags=["tags"])


def _get_video(video_id, db):
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found.")
    return v


@router.post("/{video_id}/generate", status_code=202)
def generate(video_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    background_tasks.add_task(_run, video_id)
    return {"video_id": video_id, "status": "queued"}


def _run(video_id):
    try:
        process_tagging(video_id)
    except Exception:
        pass


@router.get("/{video_id}")
def list_tags(video_id: str, category: str | None = None, name: str | None = None, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    q = select(EventTag).where(EventTag.video_id == video_id)
    if category:
        q = q.where(EventTag.tag_category == category)
    if name:
        q = q.where(EventTag.tag_name == name)
    rows = db.scalars(q.order_by(EventTag.created_at)).all()
    return [{"id": r.id, "event_id": r.event_id, "category": r.tag_category,
             "name": r.tag_name, "confidence": r.confidence, "source": r.source} for r in rows]
