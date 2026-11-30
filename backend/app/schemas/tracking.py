"""Pydantic schemas for multi-object tracking API."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TrackingStartRequest(BaseModel):
    confidence_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    max_frames: int | None = Field(default=100, ge=1)
    process_all_frames: bool = False


class TrackingJobResponse(BaseModel):
    job_id: str
    video_id: str
    status: str
    model_name: str
    confidence_threshold: float
    tracker_name: str
    total_frames: int | None
    processed_frames: int
    failed_frames: int
    total_tracks: int
    unique_track_ids: int
    processing_device: str | None
    progress_percentage: float
    processing_duration_seconds: float | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None


class TrackRecord(BaseModel):
    track_observation_id: str
    video_id: str
    frame_id: str
    frame_number: int
    timestamp_seconds: float
    track_id: int
    class_id: int
    class_name: str
    confidence: float
    bbox: dict[str, float]
    image_width: int
    image_height: int


class TrackingResultsPage(BaseModel):
    items: list[TrackRecord]
    offset: int
    limit: int
    total: int


class TrajectoryPoint(BaseModel):
    frame_number: int
    timestamp_seconds: float
    x_center: float
    y_center: float
    confidence: float


class Trajectory(BaseModel):
    track_id: int
    class_name: str
    observations: int
    first_frame: int
    last_frame: int
    first_timestamp: float
    last_timestamp: float
    points: list[TrajectoryPoint]