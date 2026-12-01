"""Persistence models for video ingestion and object detection; files remain on local storage."""
from __future__ import annotations
from datetime import datetime
from uuid import uuid4
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


def new_id() -> str:
    return uuid4().hex


class Video(Base):
    __tablename__ = "videos"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True)
    file_path: Mapped[str] = mapped_column(Text)
    file_size: Mapped[int] = mapped_column(Integer)
    format: Mapped[str] = mapped_column(String(16))
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    original_fps: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_frames: Mapped[int | None] = mapped_column(Integer, nullable=True)
    aspect_ratio: Mapped[str | None] = mapped_column(String(32), nullable=True)
    codec: Mapped[str | None] = mapped_column(String(64), nullable=True)
    upload_status: Mapped[str] = mapped_column(String(24), default="uploaded")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    jobs: Mapped[list[ProcessingJob]] = relationship(back_populates="video", cascade="all, delete-orphan")
    frames: Mapped[list[ExtractedFrame]] = relationship(back_populates="video", cascade="all, delete-orphan")
    detection_jobs: Mapped[list[DetectionJob]] = relationship(back_populates="video", cascade="all, delete-orphan")
    tracking_jobs: Mapped[list[TrackingJob]] = relationship(back_populates="video", cascade="all, delete-orphan")
    ball_observations: Mapped[list[BallObservation]] = relationship(back_populates="video", cascade="all, delete-orphan")
    identity_hypotheses: Mapped[list[IdentityHypothesis]] = relationship(back_populates="video", cascade="all, delete-orphan")
    ball_player_interactions: Mapped[list[BallPlayerInteraction]] = relationship(back_populates="video", cascade="all, delete-orphan")
    pitch_calibrations: Mapped[list[PitchCalibration]] = relationship(back_populates="video", cascade="all, delete-orphan")
    player_positions: Mapped[list[PlayerPosition]] = relationship(back_populates="video", cascade="all, delete-orphan")
    events: Mapped[list[MatchEvent]] = relationship(back_populates="video", cascade="all, delete-orphan")
    event_tags: Mapped[list[EventTag]] = relationship(back_populates="video", cascade="all, delete-orphan")
    clips: Mapped[list[ClipAsset]] = relationship(back_populates="video", cascade="all, delete-orphan")
    analytics_results: Mapped[list[AnalyticsResult]] = relationship(back_populates="video", cascade="all, delete-orphan")
    assumer_memories: Mapped[list[AssumerMemory]] = relationship(back_populates="video", cascade="all, delete-orphan")


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    sampling_fps: Mapped[float] = mapped_column(Float)
    frames_expected: Mapped[int | None] = mapped_column(Integer, nullable=True)
    frames_processed: Mapped[int] = mapped_column(Integer, default=0)
    frames_failed: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    video: Mapped[Video] = relationship(back_populates="jobs")


class ExtractedFrame(Base):
    __tablename__ = "extracted_frames"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    frame_number: Mapped[int] = mapped_column(Integer)
    timestamp_seconds: Mapped[float] = mapped_column(Float)
    original_frame_path: Mapped[str] = mapped_column(Text)
    processed_frame_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_width: Mapped[int] = mapped_column(Integer)
    original_height: Mapped[int] = mapped_column(Integer)
    processed_width: Mapped[int] = mapped_column(Integer)
    processed_height: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="frames")


Index("ix_frame_video_number", ExtractedFrame.video_id, ExtractedFrame.frame_number, unique=True)


class DetectionJob(Base):
    __tablename__ = "detection_jobs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    model_name: Mapped[str] = mapped_column(String(255))
    confidence_threshold: Mapped[float] = mapped_column(Float)
    batch_size: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    total_frames: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processed_frames: Mapped[int] = mapped_column(Integer, default=0)
    failed_frames: Mapped[int] = mapped_column(Integer, default=0)
    total_detections: Mapped[int] = mapped_column(Integer, default=0)
    processing_device: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    video: Mapped[Video] = relationship(back_populates="detection_jobs")
    detections: Mapped[list[ObjectDetection]] = relationship(back_populates="job", cascade="all, delete-orphan")
    annotated_frames: Mapped[list[AnnotatedFrame]] = relationship(back_populates="job", cascade="all, delete-orphan")


class TrackingJob(Base):
    __tablename__ = "tracking_jobs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    model_name: Mapped[str] = mapped_column(String(255))
    confidence_threshold: Mapped[float] = mapped_column(Float)
    tracker_name: Mapped[str] = mapped_column(String(64), default="bytetrack")
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    total_frames: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processed_frames: Mapped[int] = mapped_column(Integer, default=0)
    failed_frames: Mapped[int] = mapped_column(Integer, default=0)
    total_tracks: Mapped[int] = mapped_column(Integer, default=0)
    unique_track_ids: Mapped[int] = mapped_column(Integer, default=0)
    processing_device: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    video: Mapped[Video] = relationship(back_populates="tracking_jobs")
    tracks: Mapped[list[PlayerTrack]] = relationship(back_populates="job", cascade="all, delete-orphan")


class BallObservation(Base):
    __tablename__ = "ball_observations"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    tracking_job_id: Mapped[str | None] = mapped_column(ForeignKey("tracking_jobs.id"), nullable=True, index=True)
    frame_id: Mapped[str] = mapped_column(ForeignKey("extracted_frames.id"), index=True)
    frame_number: Mapped[int] = mapped_column(Integer, index=True)
    timestamp_seconds: Mapped[float] = mapped_column(Float)
    x_min: Mapped[float] = mapped_column(Float)
    y_min: Mapped[float] = mapped_column(Float)
    x_max: Mapped[float] = mapped_column(Float)
    y_max: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    image_width: Mapped[int] = mapped_column(Integer)
    image_height: Mapped[int] = mapped_column(Integer)
    is_interpolated: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="ball_observations")


class IdentityHypothesis(Base):
    __tablename__ = "identity_hypotheses"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    track_id: Mapped[int] = mapped_column(Integer, index=True)
    global_player_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    team_label: Mapped[str | None] = mapped_column(String(64), nullable=True)
    jersey_number: Mapped[str | None] = mapped_column(String(8), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    method: Mapped[str] = mapped_column(String(64), default="color_cluster")
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="identity_hypotheses")


class BallPlayerInteraction(Base):
    __tablename__ = "ball_player_interactions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    frame_number: Mapped[int] = mapped_column(Integer, index=True)
    timestamp_seconds: Mapped[float] = mapped_column(Float)
    track_id: Mapped[int] = mapped_column(Integer, index=True)
    interaction_type: Mapped[str] = mapped_column(String(64))  # proximity, possession_candidate, etc.
    distance_px: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="ball_player_interactions")


class PitchCalibration(Base):
    __tablename__ = "pitch_calibrations"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    frame_id: Mapped[str | None] = mapped_column(ForeignKey("extracted_frames.id"), nullable=True)
    method: Mapped[str] = mapped_column(String(64), default="color_mask")
    homography: Mapped[list | None] = mapped_column(JSON, nullable=True)  # 3x3 matrix
    pitch_length_m: Mapped[float] = mapped_column(Float, default=105.0)
    pitch_width_m: Mapped[float] = mapped_column(Float, default=68.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    is_valid: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="pitch_calibrations")


class PlayerPosition(Base):
    __tablename__ = "player_positions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    tracking_job_id: Mapped[str | None] = mapped_column(ForeignKey("tracking_jobs.id"), nullable=True, index=True)
    frame_id: Mapped[str] = mapped_column(ForeignKey("extracted_frames.id"), index=True)
    frame_number: Mapped[int] = mapped_column(Integer, index=True)
    timestamp_seconds: Mapped[float] = mapped_column(Float)
    track_id: Mapped[int] = mapped_column(Integer, index=True)
    class_name: Mapped[str] = mapped_column(String(64))
    x_px: Mapped[float] = mapped_column(Float)
    y_px: Mapped[float] = mapped_column(Float)
    x_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    y_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    calibration_id: Mapped[str | None] = mapped_column(ForeignKey("pitch_calibrations.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="player_positions")


class MatchEvent(Base):
    __tablename__ = "match_events"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(24), default="candidate", index=True)
    start_time: Mapped[float] = mapped_column(Float)
    end_time: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="events")
    participants: Mapped[list["EventParticipant"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    evidence: Mapped[list["EventEvidence"]] = relationship(back_populates="event", cascade="all, delete-orphan")


class EventTag(Base):
    __tablename__ = "event_tags"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    event_id: Mapped[str | None] = mapped_column(ForeignKey("match_events.id"), nullable=True, index=True)
    tag_category: Mapped[str] = mapped_column(String(32), index=True)  # event, context, entity
    tag_name: Mapped[str] = mapped_column(String(64), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    source: Mapped[str] = mapped_column(String(32), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="event_tags")


class ClipAsset(Base):
    __tablename__ = "clip_assets"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    event_id: Mapped[str | None] = mapped_column(ForeignKey("match_events.id"), nullable=True, index=True)
    clip_path: Mapped[str] = mapped_column(Text)
    start_time: Mapped[float] = mapped_column(Float)
    end_time: Mapped[float] = mapped_column(Float)
    pre_event_seconds: Mapped[float] = mapped_column(Float, default=5.0)
    post_event_seconds: Mapped[float] = mapped_column(Float, default=5.0)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="clips")
    event: Mapped[MatchEvent | None] = relationship()
    tags: Mapped[list["ClipTag"]] = relationship(back_populates="clip", cascade="all, delete-orphan")


class ClipTag(Base):
    __tablename__ = "clip_tags"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    clip_id: Mapped[str] = mapped_column(ForeignKey("clip_assets.id"), index=True)
    tag_category: Mapped[str] = mapped_column(String(32))
    tag_name: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    clip: Mapped[ClipAsset] = relationship(back_populates="tags")


class AnalyticsResult(Base):
    __tablename__ = "analytics_results"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    result_type: Mapped[str] = mapped_column(String(64), index=True)  # summary, heatmap, passing_network
    data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video] = relationship(back_populates="analytics_results")


class AssumerMemory(Base):
    __tablename__ = "assumer_memory"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    video_id: Mapped[str | None] = mapped_column(ForeignKey("videos.id"), nullable=True, index=True)
    memory_type: Mapped[str] = mapped_column(String(64), index=True)  # match_summary, player_history, etc.
    key: Mapped[str] = mapped_column(String(128), index=True)
    value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source: Mapped[str] = mapped_column(String(64), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    video: Mapped[Video | None] = relationship(back_populates="assumer_memories")


class EventParticipant(Base):
    __tablename__ = "event_participants"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    event_id: Mapped[str] = mapped_column(ForeignKey("match_events.id"), index=True)
    track_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    global_player_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    role: Mapped[str] = mapped_column(String(64), default="primary")
    event: Mapped[MatchEvent] = relationship(back_populates="participants")


class EventEvidence(Base):
    __tablename__ = "event_evidence"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    event_id: Mapped[str] = mapped_column(ForeignKey("match_events.id"), index=True)
    evidence_type: Mapped[str] = mapped_column(String(64))  # detection_id, track_id, frame_id, ball_observation, etc.
    reference_id: Mapped[str] = mapped_column(String(64))
    frame_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timestamp_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    event: Mapped[MatchEvent] = relationship(back_populates="evidence")


class PlayerTrack(Base):
    __tablename__ = "player_tracks"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    tracking_job_id: Mapped[str] = mapped_column(ForeignKey("tracking_jobs.id"), index=True)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    frame_id: Mapped[str] = mapped_column(ForeignKey("extracted_frames.id"), index=True)
    frame_number: Mapped[int] = mapped_column(Integer, index=True)
    timestamp_seconds: Mapped[float] = mapped_column(Float)
    track_id: Mapped[int] = mapped_column(Integer, index=True)
    class_id: Mapped[int] = mapped_column(Integer)
    class_name: Mapped[str] = mapped_column(String(64))
    confidence: Mapped[float] = mapped_column(Float)
    x_min: Mapped[float] = mapped_column(Float)
    y_min: Mapped[float] = mapped_column(Float)
    x_max: Mapped[float] = mapped_column(Float)
    y_max: Mapped[float] = mapped_column(Float)
    image_width: Mapped[int] = mapped_column(Integer)
    image_height: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    job: Mapped[TrackingJob] = relationship(back_populates="tracks")


Index("ix_track_job_frame", PlayerTrack.tracking_job_id, PlayerTrack.frame_id)
Index("ix_track_job_trackid", PlayerTrack.tracking_job_id, PlayerTrack.track_id)


class ObjectDetection(Base):
    __tablename__ = "object_detections"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    detection_job_id: Mapped[str] = mapped_column(ForeignKey("detection_jobs.id"), index=True)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), index=True)
    frame_id: Mapped[str] = mapped_column(ForeignKey("extracted_frames.id"), index=True)
    frame_number: Mapped[int] = mapped_column(Integer, index=True)
    timestamp_seconds: Mapped[float] = mapped_column(Float)
    class_id: Mapped[int] = mapped_column(Integer)
    class_name: Mapped[str] = mapped_column(String(64), index=True)
    confidence: Mapped[float] = mapped_column(Float)
    x_min: Mapped[float] = mapped_column(Float)
    y_min: Mapped[float] = mapped_column(Float)
    x_max: Mapped[float] = mapped_column(Float)
    y_max: Mapped[float] = mapped_column(Float)
    image_width: Mapped[int] = mapped_column(Integer)
    image_height: Mapped[int] = mapped_column(Integer)
    normalized_bbox: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    job: Mapped[DetectionJob] = relationship(back_populates="detections")


Index("ix_detection_job_frame", ObjectDetection.detection_job_id, ObjectDetection.frame_id)
Index("ix_detection_video_job", ObjectDetection.video_id, ObjectDetection.detection_job_id)


class AnnotatedFrame(Base):
    __tablename__ = "annotated_frames"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    detection_job_id: Mapped[str] = mapped_column(ForeignKey("detection_jobs.id"), index=True)
    frame_id: Mapped[str] = mapped_column(ForeignKey("extracted_frames.id"), index=True)
    original_frame_path: Mapped[str] = mapped_column(Text)
    annotated_frame_path: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    job: Mapped[DetectionJob] = relationship(back_populates="annotated_frames")


Index("ix_annotated_job_frame", AnnotatedFrame.detection_job_id, AnnotatedFrame.frame_id, unique=True)
