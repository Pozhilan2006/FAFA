"""Clip generation and retrieval endpoints."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import ClipAsset, ClipTag, Video
from ...workers.clip_worker import process_clips

router = APIRouter(prefix="/clips", tags=["clips"])


def _get_video(video_id, db):
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found.")
    return v


@router.post("/{video_id}/generate", status_code=202)
def generate(video_id: str, background_tasks: BackgroundTasks, event_id: str | None = None, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    ids = [event_id] if event_id else None
    background_tasks.add_task(_run, video_id, ids)
    return {"video_id": video_id, "status": "queued"}


def _run(video_id, ids):
    try:
        process_clips(video_id, ids)
    except Exception:
        pass


@router.get("/{video_id}")
def list_clips(video_id: str, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    rows = db.scalars(select(ClipAsset).where(ClipAsset.video_id == video_id).order_by(ClipAsset.created_at.desc())).all()
    out = []
    for c in rows:
        tags = db.scalars(select(ClipTag).where(ClipTag.clip_id == c.id)).all()
        out.append({
            "id": c.id, "video_id": c.video_id, "event_id": c.event_id,
            "clip_url": f"/api/clips/{video_id}/file/{c.id}",
            "start_time": c.start_time, "end_time": c.end_time,
            "duration_seconds": c.duration_seconds, "status": c.status,
            "error_message": c.error_message,
            "tags": [{"category": t.tag_category, "name": t.tag_name} for t in tags],
        })
    return out


@router.get("/{video_id}/file/{clip_id}")
def clip_file(video_id: str, clip_id: str, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    c = db.get(ClipAsset, clip_id)
    if not c or c.video_id != video_id:
        raise HTTPException(404, "Clip not found.")
    p = Path(c.clip_path)
    if not p.is_file():
        raise HTTPException(410, "Clip file no longer available.")
    return FileResponse(p, media_type="video/mp4")
