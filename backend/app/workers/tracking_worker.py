"""Background worker for multi-object tracking jobs over extracted frames."""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from sqlalchemy import delete, select

from ..core.config import settings
from ..database.connection import SessionLocal
from ..database.models import ExtractedFrame, PlayerTrack, TrackingJob, Video
from ..services.detection.model_loader import load_model
from ..services.tracking.tracker import run_tracking_on_frames

logger = logging.getLogger(__name__)


def _cleanup_job_outputs(database, job_id: str, video_id: str) -> None:
    database.execute(delete(PlayerTrack).where(PlayerTrack.tracking_job_id == job_id))
    out_dir = settings.storage_path / "tracking" / video_id / job_id
    if out_dir.exists():
        try:
            for p in out_dir.glob("*"):
                try:
                    p.unlink(missing_ok=True)
                except Exception:
                    pass
            out_dir.rmdir()
        except Exception:
            pass


def process_tracking(job_id: str, max_frames: int | None = None) -> None:
    database = SessionLocal()
    try:
        job = database.get(TrackingJob, job_id)
        if not job:
            return
        video = database.get(Video, job.video_id)
        if not video:
            raise ValueError("Video record no longer exists.")
        job.status = "processing"
        job.started_at = datetime.utcnow()
        job.error_message = None
        database.commit()

        _cleanup_job_outputs(database, job.id, video.id)
        database.commit()

        q = select(ExtractedFrame).where(ExtractedFrame.video_id == video.id).order_by(ExtractedFrame.frame_number)
        if max_frames is not None:
            q = q.limit(max_frames)
        frames = database.scalars(q).all()
        job.total_frames = len(frames)
        database.commit()
        if not frames:
            raise ValueError("No extracted frames found for this video. Run frame extraction before tracking.")

        model, info = load_model()
        job.model_name = info.model_name
        job.processing_device = info.device
        database.commit()

        processed = 0
        failed = 0
        total_tracks = 0
        unique_ids: set[int] = set()
        for start in range(0, len(frames), max(1, job.batch_size if hasattr(job, "batch_size") else 4)):
            pass
        # Process in one pass to maintain tracker state; batch_size only informational
        result = run_tracking_on_frames(
            model,
            frames,
            confidence_threshold=float(job.confidence_threshold),
            device=info.device,
        )
        for item in result["results"]:
            frame = item["frame"]
            if item["error"]:
                failed += 1
                continue
            for tr in item["tracks"]:
                database.add(PlayerTrack(
                    tracking_job_id=job.id,
                    video_id=video.id,
                    frame_id=frame.id,
                    frame_number=int(tr["frame_number"]),
                    timestamp_seconds=float(tr["timestamp_seconds"]),
                    track_id=int(tr["track_id"]),
                    class_id=int(tr["class_id"]),
                    class_name=str(tr["class_name"]),
                    confidence=float(tr["confidence"]),
                    x_min=float(tr["x_min"]),
                    y_min=float(tr["y_min"]),
                    x_max=float(tr["x_max"]),
                    y_max=float(tr["y_max"]),
                    image_width=int(tr["image_width"]),
                    image_height=int(tr["image_height"]),
                ))
                unique_ids.add(int(tr["track_id"]))
            processed += 1
            total_tracks += len(item["tracks"])
        job.processed_frames = processed
        job.failed_frames = failed
        job.total_tracks = total_tracks
        job.unique_track_ids = len(unique_ids)
        job.status = "completed"
        job.completed_at = datetime.utcnow()
        database.commit()
        logger.info("Tracking job %s completed: processed=%s failed=%s tracks=%s unique=%s device=%s",
                    job.id, processed, failed, total_tracks, len(unique_ids), job.processing_device)
    except Exception as exc:
        logger.exception("Tracking job %s failed", job_id)
        database.rollback()
        job = database.get(TrackingJob, job_id)
        if job:
            job.status = "failed"
            job.error_message = str(exc)
            job.completed_at = datetime.utcnow()
            database.commit()
    finally:
        database.close()