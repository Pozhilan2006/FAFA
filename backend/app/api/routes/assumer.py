"""Assumer AI memory: persistent match/player memory store and retrieval."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import AssumerMemory, Video

router = APIRouter(prefix="/assumer", tags=["assumer"])


def _get_video(video_id, db):
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found.")
    return v


@router.post("/{video_id}/remember")
def remember(video_id: str, memory_type: str, key: str, value: dict, source: str = "system", db: Session = Depends(get_db)):
    _get_video(video_id, db)
    m = AssumerMemory(video_id=video_id, memory_type=memory_type, key=key, value=value, source=source)
    db.add(m); db.commit(); db.refresh(m)
    return {"id": m.id, "video_id": video_id, "memory_type": memory_type, "key": key}


@router.get("/{video_id}/recall")
def recall(video_id: str, memory_type: str | None = None, key: str | None = None, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    q = select(AssumerMemory).where(AssumerMemory.video_id == video_id)
    if memory_type:
        q = q.where(AssumerMemory.memory_type == memory_type)
    if key:
        q = q.where(AssumerMemory.key == key)
    rows = db.scalars(q.order_by(AssumerMemory.created_at.desc())).all()
    return [{"id": r.id, "memory_type": r.memory_type, "key": r.key, "value": r.value, "source": r.source, "created_at": r.created_at.isoformat()} for r in rows]


@router.post("/global/remember")
def remember_global(memory_type: str, key: str, value: dict, source: str = "system", db: Session = Depends(get_db)):
    m = AssumerMemory(video_id=None, memory_type=memory_type, key=key, value=value, source=source)
    db.add(m); db.commit(); db.refresh(m)
    return {"id": m.id, "memory_type": memory_type, "key": key}


@router.get("/global/recall")
def recall_global(memory_type: str | None = None, key: str | None = None, db: Session = Depends(get_db)):
    q = select(AssumerMemory).where(AssumerMemory.video_id.is_(None))
    if memory_type:
        q = q.where(AssumerMemory.memory_type == memory_type)
    if key:
        q = q.where(AssumerMemory.key == key)
    rows = db.scalars(q.order_by(AssumerMemory.created_at.desc())).all()
    return [{"id": r.id, "memory_type": r.memory_type, "key": r.key, "value": r.value, "source": r.source, "created_at": r.created_at.isoformat()} for r in rows]
