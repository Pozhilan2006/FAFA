"""Ball intelligence endpoints: observations, interactions, identity hypotheses."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import BallObservation, BallPlayerInteraction, IdentityHypothesis, Video
from ...workers.ball_intelligence_worker import process_ball_intelligence

router = APIRouter(prefix="/ball", tags=["ball"])


def _get_video(video_id, db):
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found.")
    return v


@router.post("/{video_id}/analyze", status_code=202)
def analyze(video_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    background_tasks.add_task(_run, video_id)
    return {"video_id": video_id, "status": "queued"}


def _run(video_id):
    try:
        process_ball_intelligence(video_id)
    except Exception:
        pass


@router.get("/{video_id}/observations")
def observations(video_id: str, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    rows = db.scalars(select(BallObservation).where(BallObservation.video_id == video_id).order_by(BallObservation.frame_number)).all()
    return [{"id": r.id, "frame_number": r.frame_number, "timestamp_seconds": r.timestamp_seconds,
             "bbox": {"x_min": r.x_min, "y_min": r.y_min, "x_max": r.x_max, "y_max": r.y_max},
             "confidence": r.confidence, "interpolated": r.is_interpolated} for r in rows]


@router.get("/{video_id}/interactions")
def interactions(video_id: str, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    rows = db.scalars(select(BallPlayerInteraction).where(BallPlayerInteraction.video_id == video_id).order_by(BallPlayerInteraction.frame_number)).all()
    return [{"id": r.id, "frame_number": r.frame_number, "timestamp_seconds": r.timestamp_seconds,
             "track_id": r.track_id, "type": r.interaction_type, "distance_px": r.distance_px,
             "confidence": r.confidence} for r in rows]


@router.get("/{video_id}/identities")
def identities(video_id: str, db: Session = Depends(get_db)):
    _get_video(video_id, db)
    rows = db.scalars(select(IdentityHypothesis).where(IdentityHypothesis.video_id == video_id)).all()
    return [{"id": r.id, "track_id": r.track_id, "global_player_id": r.global_player_id,
             "team_label": r.team_label, "jersey_number": r.jersey_number,
              "confidence": r.confidence, "method": r.method, "evidence": r.evidence} for r in rows]