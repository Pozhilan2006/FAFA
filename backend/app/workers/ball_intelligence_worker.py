"""Background worker for ball intelligence over tracking results."""
from __future__ import annotations

import logging
from datetime import datetime
from sqlalchemy import delete, select

from ..core.config import settings
from ..database.connection import SessionLocal
from ..database.models import BallObservation, BallPlayerInteraction, IdentityHypothesis, PlayerTrack, TrackingJob, Video
from ..services.ball_intelligence import ball_observations_from_tracks, ball_player_interactions
from ..services.identity import build_identity_hypotheses

logger = logging.getLogger(__name__)


def process_ball_intelligence(video_id: str, tracking_job_id: str | None = None) -> dict:
    database = SessionLocal()
    try:
        video = database.get(Video, video_id)
        if not video:
            raise ValueError("Video not found.")
        job = None
        if tracking_job_id:
            job = database.get(TrackingJob, tracking_job_id)
        else:
            job = database.scalar(select(TrackingJob).where(TrackingJob.video_id == video_id).order_by(TrackingJob.started_at.desc().nullslast(), TrackingJob.id.desc()))
        if not job:
            raise ValueError("No tracking job found. Run tracking first.")
        # cleanup
        database.execute(delete(BallObservation).where(BallObservation.video_id == video_id))
        database.execute(delete(BallPlayerInteraction).where(BallPlayerInteraction.video_id == video_id))
        database.execute(delete(IdentityHypothesis).where(IdentityHypothesis.video_id == video_id))
        database.commit()

        tracks = database.scalars(select(PlayerTrack).where(PlayerTrack.tracking_job_id == job.id)).all()
        track_dicts = [{
            "frame_number": t.frame_number,
            "timestamp_seconds": t.timestamp_seconds,
            "track_id": t.track_id,
            "class_name": t.class_name,
            "confidence": t.confidence,
            "bbox": {"x_min": t.x_min, "y_min": t.y_min, "x_max": t.x_max, "y_max": t.y_max},
            "image_width": t.image_width,
            "image_height": t.image_height,
        } for t in tracks]

        ball_obs = ball_observations_from_tracks(track_dicts)
        player_obs = [t for t in track_dicts if t["class_name"] == "person"]
        interactions = ball_player_interactions(ball_obs, player_obs)

        for b in ball_obs:
            database.add(BallObservation(
                video_id=video_id,
                tracking_job_id=job.id,
                frame_id=database.scalar(select(PlayerTrack.frame_id).where(PlayerTrack.tracking_job_id == job.id, PlayerTrack.frame_number == b["frame_number"], PlayerTrack.track_id == b["track_id"]).limit(1)) or "",
                frame_number=b["frame_number"],
                timestamp_seconds=b["timestamp_seconds"],
                x_min=b["x_min"], y_min=b["y_min"], x_max=b["x_max"], y_max=b["y_max"],
                confidence=b["confidence"],
                image_width=b["image_width"],
                image_height=b["image_height"],
            ))
        for inter in interactions:
            database.add(BallPlayerInteraction(
                video_id=video_id,
                frame_number=inter["frame_number"],
                timestamp_seconds=inter["timestamp_seconds"],
                track_id=inter["track_id"],
                interaction_type=inter["interaction_type"],
                distance_px=inter["distance_px"],
                confidence=inter["confidence"],
            ))
        hypotheses = build_identity_hypotheses(player_obs)
        for h in hypotheses:
            database.add(IdentityHypothesis(
                video_id=video_id,
                track_id=h["track_id"],
                global_player_id=h["global_player_id"],
                team_label=h["team_label"],
                jersey_number=h["jersey_number"],
                confidence=h["confidence"],
                method=h["method"],
                evidence=h["evidence"],
            ))
        database.commit()
        return {
            "video_id": video_id,
            "tracking_job_id": job.id,
            "ball_observations": len(ball_obs),
            "interactions": len(interactions),
            "identity_hypotheses": len(hypotheses),
            "possession_candidates": sum(1 for i in interactions if i["interaction_type"] == "possession_candidate"),
        }
    except Exception as exc:
        logger.exception("Ball intelligence failed for video %s", video_id)
        database.rollback()
        raise
    finally:
        database.close()