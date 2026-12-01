"""Spatial intelligence endpoints: calibration and mapped positions."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import PitchCalibration, PlayerPosition, Video
from ...workers.spatial_worker import process_spatial

router = APIRouter(prefix="/spatial", tags=["spatial"])


def _get_video(video_id, db):
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found.")
    return v


@router.post("/{video_id}/calibrate", status_code=202)
def calibrate(video_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    background_tasks.add_task(_run, video_id)
    return {"video_id": video_id, "status": "queued"}


def _run(video_id):
    try:
        process_spatial(video_id)
    except Exception:
        pass


@router.get("/{video_id}/calibration")
def calibration(video_id: str, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    c = db.scalar(select(PitchCalibration).where(PitchCalibration.video_id == video_id).order_by(PitchCalibration.created_at.desc()))
    if not c:
        raise HTTPException(404, "No calibration found.")
    return {"id": c.id, "method": c.method, "homography": c.homography,
            "pitch_length_m": c.pitch_length_m, "pitch_width_m": c.pitch_width_m,
            "confidence": c.confidence, "is_valid": c.is_valid}


@router.get("/{video_id}/positions")
def positions(video_id: str, limit: int = 200, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    rows = db.scalars(select(PlayerPosition).where(PlayerPosition.video_id == video_id).order_by(PlayerPosition.frame_number, PlayerPosition.track_id).limit(limit)).all()
    return [{"id": r.id, "frame_number": r.frame_number, "timestamp_seconds": r.timestamp_seconds,
             "track_id": r.track_id, "class_name": r.class_name,
             "x_px": r.x_px, "y_px": r.y_px, "x_m": r.x_m, "y_m": r.y_m} for r in rows]
