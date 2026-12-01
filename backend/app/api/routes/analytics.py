"""Analytics endpoints."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import AnalyticsResult, Video
from ...workers.analytics_worker import process_analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _get_video(video_id, db):
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found.")
    return v


@router.post("/{video_id}/compute", status_code=202)
def compute(video_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    background_tasks.add_task(_run, video_id)
    return {"video_id": video_id, "status": "queued"}


def _run(video_id):
    try:
        process_analytics(video_id)
    except Exception:
        pass


@router.get("/{video_id}")
def get_results(video_id: str, result_type: str | None = None, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    q = select(AnalyticsResult).where(AnalyticsResult.video_id == video_id)
    if result_type:
        q = q.where(AnalyticsResult.result_type == result_type)
    rows = db.scalars(q.order_by(AnalyticsResult.created_at.desc())).all()
    # latest per type
    latest = {}
    for r in rows:
        if r.result_type not in latest:
            latest[r.result_type] = r
    return {k: {"id": v.id, "type": v.result_type, "data": v.data, "created_at": v.created_at.isoformat()} for k, v in latest.items()}
