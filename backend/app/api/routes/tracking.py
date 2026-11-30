"""Multi-object tracking endpoints: jobs, results, trajectories."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.connection import get_db
from ...database.models import ExtractedFrame, PlayerTrack, TrackingJob, Video
from ...schemas.tracking import (
    TrackRecord,
    TrackingJobResponse,
    TrackingResultsPage,
    TrackingStartRequest,
    Trajectory,
    TrajectoryPoint,
)
from ...services.detection.model_loader import describe_model
from ...workers.tracking_worker import process_tracking

router = APIRouter(prefix="/tracking", tags=["tracking"])


def _get_video(video_id: str, db: Session) -> Video:
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video was not found.")
    return video


def _latest_job(video_id: str, db: Session) -> TrackingJob | None:
    return db.scalar(select(TrackingJob).where(TrackingJob.video_id == video_id).order_by(TrackingJob.started_at.desc().nullslast(), TrackingJob.id.desc()))


def _job_response(job: TrackingJob) -> TrackingJobResponse:
    attempted = job.processed_frames + job.failed_frames
    if job.status == "completed":
        progress = 100.0
    elif job.total_frames and job.total_frames > 0:
        progress = round(min(100.0, max(0.0, (attempted / job.total_frames) * 100.0)), 2)
    else:
        progress = 0.0
    duration = None
    if job.started_at:
        end = job.completed_at or datetime.utcnow()
        duration = max(0.0, (end - job.started_at).total_seconds())
    return TrackingJobResponse(
        job_id=job.id, video_id=job.video_id, status=job.status, model_name=job.model_name,
        confidence_threshold=job.confidence_threshold, tracker_name=job.tracker_name,
        total_frames=job.total_frames, processed_frames=job.processed_frames, failed_frames=job.failed_frames,
        total_tracks=job.total_tracks, unique_track_ids=job.unique_track_ids, processing_device=job.processing_device,
        progress_percentage=progress,
        processing_duration_seconds=round(duration, 3) if duration is not None else None,
        error_message=job.error_message, started_at=job.started_at, completed_at=job.completed_at,
    )


@router.post("/{video_id}/start", response_model=TrackingJobResponse, status_code=202)
def start_tracking(video_id: str, payload: TrackingStartRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> TrackingJobResponse:
    _get_video(video_id, db)
    active = db.scalar(select(TrackingJob).where(TrackingJob.video_id == video_id, TrackingJob.status.in_(["queued", "processing"])))
    if active:
        raise HTTPException(status_code=409, detail=f"Tracking job {active.id} is already {active.status} for this video.")
    frame_count = db.scalar(select(func.count()).select_from(ExtractedFrame).where(ExtractedFrame.video_id == video_id)) or 0
    if frame_count == 0:
        raise HTTPException(status_code=409, detail="No extracted frames available. Run frame extraction before tracking.")
    effective_total = frame_count if payload.process_all_frames else min(frame_count, payload.max_frames or frame_count)
    model = describe_model()
    job = TrackingJob(
        video_id=video_id,
        model_name=str(model.get("model_name") or "yolov8n.pt"),
        confidence_threshold=payload.confidence_threshold,
        tracker_name="bytetrack",
        status="queued",
        total_frames=effective_total,
        processing_device=str(model.get("device") or "cpu"),
    )
    db.add(job); db.commit(); db.refresh(job)
    max_frames = None if payload.process_all_frames else payload.max_frames
    background_tasks.add_task(process_tracking, job.id, max_frames)
    return _job_response(job)


@router.get("/{video_id}/status", response_model=TrackingJobResponse)
def tracking_status(video_id: str, job_id: str | None = Query(None), db: Session = Depends(get_db)) -> TrackingJobResponse:
    _get_video(video_id, db)
    job = db.get(TrackingJob, job_id) if job_id else _latest_job(video_id, db)
    if not job or job.video_id != video_id:
        raise HTTPException(status_code=404, detail="No tracking job exists for this video.")
    return _job_response(job)


@router.get("/{video_id}/results", response_model=TrackingResultsPage)
def tracking_results(video_id: str, job_id: str | None = Query(None), offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)) -> TrackingResultsPage:
    _get_video(video_id, db)
    job = db.get(TrackingJob, job_id) if job_id else _latest_job(video_id, db)
    if not job or job.video_id != video_id:
        raise HTTPException(status_code=404, detail="No tracking job exists for this video.")
    total = db.scalar(select(func.count()).select_from(PlayerTrack).where(PlayerTrack.tracking_job_id == job.id)) or 0
    rows = db.scalars(select(PlayerTrack).where(PlayerTrack.tracking_job_id == job.id).order_by(PlayerTrack.frame_number, PlayerTrack.track_id).offset(offset).limit(limit)).all()
    items = [TrackRecord(
        track_observation_id=r.id, video_id=r.video_id, frame_id=r.frame_id, frame_number=r.frame_number,
        timestamp_seconds=r.timestamp_seconds, track_id=r.track_id, class_id=r.class_id, class_name=r.class_name,
        confidence=r.confidence, bbox={"x_min": r.x_min, "y_min": r.y_min, "x_max": r.x_max, "y_max": r.y_max},
        image_width=r.image_width, image_height=r.image_height) for r in rows]
    return TrackingResultsPage(items=items, offset=offset, limit=limit, total=int(total))


@router.get("/{video_id}/trajectories", response_model=list[Trajectory])
def tracking_trajectories(video_id: str, job_id: str | None = Query(None), class_name: str | None = Query(None), db: Session = Depends(get_db)) -> list[Trajectory]:
    _get_video(video_id, db)
    job = db.get(TrackingJob, job_id) if job_id else _latest_job(video_id, db)
    if not job or job.video_id != video_id:
        raise HTTPException(status_code=404, detail="No tracking job exists for this video.")
    q = select(PlayerTrack).where(PlayerTrack.tracking_job_id == job.id)
    if class_name:
        q = q.where(PlayerTrack.class_name == class_name)
    rows = db.scalars(q.order_by(PlayerTrack.track_id, PlayerTrack.frame_number)).all()
    grouped: dict[int, list[PlayerTrack]] = {}
    for r in rows:
        grouped.setdefault(r.track_id, []).append(r)
    out = []
    for tid, obs in grouped.items():
        obs_sorted = sorted(obs, key=lambda x: x.frame_number)
        points = [TrajectoryPoint(frame_number=o.frame_number, timestamp_seconds=o.timestamp_seconds,
                                 x_center=(o.x_min + o.x_max) / 2.0, y_center=(o.y_min + o.y_max) / 2.0,
                                 confidence=o.confidence) for o in obs_sorted]
        out.append(Trajectory(track_id=tid, class_name=obs_sorted[0].class_name, observations=len(obs_sorted),
                             first_frame=obs_sorted[0].frame_number, last_frame=obs_sorted[-1].frame_number,
                             first_timestamp=obs_sorted[0].timestamp_seconds, last_timestamp=obs_sorted[-1].timestamp_seconds,
                             points=points))
    return out