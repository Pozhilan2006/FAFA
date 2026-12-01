"""Background worker for spatial intelligence: calibration + position mapping."""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from sqlalchemy import delete, select

from ..core.config import settings
from ..database.connection import SessionLocal
from ..database.models import ExtractedFrame, PitchCalibration, PlayerPosition, PlayerTrack, TrackingJob, Video
from ..services.spatial import calibrate, image_to_pitch

logger = logging.getLogger(__name__)


def process_spatial(video_id: str, tracking_job_id: str | None = None, frame_sample: int = 1) -> dict:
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

        # calibrate on first available frame
        first_frame = database.scalars(select(ExtractedFrame).where(ExtractedFrame.video_id == video_id).order_by(ExtractedFrame.frame_number).limit(1)).first()
        if not first_frame:
            raise ValueError("No extracted frames.")
        path = Path(first_frame.processed_frame_path or first_frame.original_frame_path)
        image = cv2.imread(str(path))
        if image is None:
            raise ValueError("Unreadable frame for calibration.")
        cal = calibrate(image)
        H = None
        if cal["homography"] is not None:
            H = np.array(cal["homography"], dtype=float)
        calib = PitchCalibration(
            video_id=video_id,
            frame_id=first_frame.id,
            method="color_mask",
            homography=cal["homography"],
            pitch_length_m=105.0,
            pitch_width_m=68.0,
            confidence=cal["confidence"],
            is_valid=cal["is_valid"],
        )
        database.add(calib)
        database.flush()

        # cleanup prior positions
        database.execute(delete(PlayerPosition).where(PlayerPosition.video_id == video_id))
        database.commit()

        tracks = database.scalars(select(PlayerTrack).where(PlayerTrack.tracking_job_id == job.id)).all()
        count = 0
        for t in tracks:
            if frame_sample > 1 and (t.frame_number % frame_sample) != 0:
                continue
            xm, ym = image_to_pitch(H, (t.x_min + t.x_max) / 2.0, (t.y_min + t.y_max) / 2.0)
            database.add(PlayerPosition(
                video_id=video_id,
                tracking_job_id=job.id,
                frame_id=t.frame_id,
                frame_number=t.frame_number,
                timestamp_seconds=t.timestamp_seconds,
                track_id=t.track_id,
                class_name=t.class_name,
                x_px=(t.x_min + t.x_max) / 2.0,
                y_px=(t.y_min + t.y_max) / 2.0,
                x_m=xm,
                y_m=ym,
                calibration_id=calib.id,
            ))
            count += 1
        database.commit()
        return {
            "video_id": video_id,
            "calibration_id": calib.id,
            "calibration_valid": calib.is_valid,
            "calibration_confidence": calib.confidence,
            "pitch_corners": cal["image_corners"],
            "positions_mapped": count,
            "total_tracks": len(tracks),
        }
    except Exception as exc:
        logger.exception("Spatial processing failed for video %s", video_id)
        database.rollback()
        raise
    finally:
        database.close()
