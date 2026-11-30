# FAFA Architecture

## Overview

FAFA is a modular football video intelligence platform. Raw match footage flows through ingestion, frame extraction, object detection, tracking, identity, spatial intelligence, event detection, tagging, clip generation, search, and analytics.

## Components

### Backend (FastAPI, Python)
- `backend/app/main.py` — application entry, router registration, startup (storage + DB init)
- `backend/app/api/` — API routes (clubs, matches, players, teams, videos, vision, detection)
- `backend/app/core/config.py` — environment-backed settings
- `backend/app/database/` — SQLAlchemy models, connection, base
- `backend/app/schemas/` — Pydantic schemas (video, detection)
- `backend/app/services/` — video validation, metadata, frame extraction, detection (model loader, inference, postprocessing, annotation)
- `backend/app/workers/` — async background workers (video processing, detection)

### Frontend (Next.js, React, TypeScript)
- `frontend/src/app/page.tsx` — dashboard (video selection, Module 1 frame extraction, Module 2 detection)
- `frontend/src/components/` — reusable UI (FrameGallery, ProcessingStatus, VideoMetadata, VideoPreview, VideoUploader, detection/*)
- `frontend/src/services/api.ts` — typed API client
- `frontend/src/types/` — TypeScript contracts

### Storage
- `storage/uploads/` — original videos
- `storage/frames/<video_id>/original|processed/` — extracted frames
- `storage/detections/annotated_frames/<video_id>/<job_id>/` — annotated detection frames
- `storage/football_analytics.db` — SQLite (dev default)

### Shared Contracts
- `shared/data_contracts/` — JSON schemas (observation, event, identity)

### Computer Vision
- `computer_vision/` — placeholders for detection, tracking, identification, pitch mapping, event detection, output

## Database Entities (implemented)
- Video, ProcessingJob, ExtractedFrame
- DetectionJob, ObjectDetection, AnnotatedFrame

## Data Flow
Upload → validate → metadata → frame extraction → (optional) YOLO detection → annotated frames + DB records → frontend display with provenance (video_id, frame_id, frame_number, timestamp).

## Key Conventions
- IDs: string (uuid4 hex, 32 chars)
- Timestamps: video-relative seconds (float)
- Coordinates: pixels for image bboxes; metres for pitch (nullable until calibration)
- Confidence: 0.0–1.0
- Event status: candidate/validated/rejected (future modules)
- Media stored on filesystem, not in DB
EOF
filePath: F:\FAFA\football-analytics-platform\docs\FAFA_ARCHITECTURE.md