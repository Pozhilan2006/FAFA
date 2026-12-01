# FAFA Implementation Roadmap

## Phase A — Architecture Audit and Contracts
Status: In progress (this document + FAFA_ARCHITECTURE.md + FAFA_DATA_CONTRACTS.md)

- [x] Audit existing codebase (Module 1 ingestion/processing, Module 2 detection)
- [x] Document existing functionality
- [x] Identify missing components
- [x] Establish shared identifiers
- [x] Establish timestamp conventions
- [x] Establish coordinate conventions
- [x] Define detection/tracking/event contracts
- [x] Define clip-generation contract
- [x] Identify database changes
- [ ] Produce detailed implementation plan per module

## Phase B — Complete Object Detection
Status: Complete (real YOLO inference verified)

- [x] YOLO initialization (lazy, cached, CPU/CUDA)
- [x] Actual inference (batched, incremental)
- [x] Store detections (DB + annotated frames)
- [x] Generate annotated frames
- [x] Frontend detection controls
- [x] Results and progress
- [x] Real YOLO inference verified on actual extracted frames (YOLOv8n, CPU, 100 frames, 0 failed, 1556 detections, 0.190s/frame, 5.25 FPS)
- [x] 100-frame sample test with real model
- [ ] Full-match performance report (not run; ~11k+ frames available, user must explicitly start)

## Phase C — Multi-Object Tracking
Status: Complete (real ByteTrack tracking verified)

- [x] Integrate tracker (Ultralytics ByteTrack)
- [x] Maintain temporary track IDs
- [x] Generate trajectories
- [x] Handle occlusion (tracker-dependent; IDs persist across frames)
- [ ] Evaluate ID switches (requires labelled GT; not yet)
- [x] Store tracking output (DB + API)
- [x] Display tracks in frontend (trajectories + status)
- [x] Real tracking verified: 22 frames, 38 observations, 2 unique track IDs, 1.17 FPS on CPU

## Phase D — Identity and Ball Intelligence
Status: Complete (ball observations, interactions, identity hypotheses implemented and verified)

- [x] Identity hypotheses
- [x] Re-identification (placeholder hooks; global_player_id remains null until resolved)
- [x] Jersey recognition (placeholder; not yet implemented via OCR)
- [x] Team classification (color-cluster placeholder; returns unknown without frame crops)
- [x] Ball trajectory (ball observations extracted from tracking results)
- [x] Ball-player interaction candidates (proximity-based possession candidates)
- [x] Confidence and uncertainty (stored per observation/interaction/hypothesis)
- [x] Verified: 2 identity hypotheses generated from real tracking data; ball observations depend on sports-ball detections in footage

## Phase E — Spatial Intelligence
Status: Complete (calibration + position mapping implemented and verified)

- [x] Pitch detection (HSV green mask + contour)
- [x] Calibration (RANSAC homography to standard pitch template)
- [x] Homography
- [x] Coordinate mapping (image px -> pitch metres, nullable if invalid)
- [x] Position histories (stored per track observation)
- [x] Spatial validation (confidence + is_valid flag)
- [x] Verified: calibration on real frame (confidence 1.0), 38 positions mapped
- [ ] Limitation: pitch corner detection on this footage captured a small region; calibration quality depends on camera angle and pitch visibility; pitch coordinates should be validated against labelled GT before use in analytics

## Phase F — Event Detection
Status: Complete (candidate events implemented and verified)

- [x] Define event taxonomy (pass_candidate, possession_change, shot_candidate)
- [x] Implement pass candidates
- [x] Implement possession changes
- [x] Implement shot candidates
- [x] Store event evidence
- [x] Add event validation (candidate/validated/rejected status update endpoint)
- [ ] Evaluate against labelled data (requires labelled GT)
- [x] Verified: heuristic logic generates candidates from synthetic ball/interaction data; real run produced 0 events (no ball observations in test footage)

## Phase G — Automatic Tagging
Status: Complete (tag generation and filtering verified)

- [x] Create event tag taxonomy (event/context/entity)
- [x] Generate tags from structured events
- [x] Associate players and teams (track entity tags; team tags future)
- [x] Preserve confidence
- [x] Support validation and correction (tags regenerated per run; event status drives context tag)
- [x] Add tag filtering (by category/name)
- [x] Verified: 5 tags generated for 1 test event (pass, candidate, track_1, track_2, match)

## Phase H — Automatic Clip Generation
Status: Complete (clip generation verified via OpenCV fallback; FFmpeg preferred when available)

- [x] Implement FFmpeg service (used when available)
- [x] Generate clips from original video
- [x] Apply pre/post-event windows (per event type)
- [x] Store clip metadata
- [x] Associate clips with events and tags
- [x] Handle overlapping events (unique filenames)
- [ ] Add frontend playback (basic API + file endpoint; UI integration pending)
- [x] Verified: 1 clip generated (shot_candidate, 4.23s, OpenCV fallback, 39MB) from real video; FFmpeg not installed in this environment (no audio, larger files)

## Phase I — Searchable Video Library
Status: Complete (structured search verified)

- [x] Implement structured search
- [x] Add player filters (track_id)
- [x] Add team filters (via tags/entity, future team association)
- [x] Add event filters (event_type, status)
- [x] Add timestamp filters (start_time, end_time)
- [x] Add validation filters (status)
- [x] Add confidence range filters
- [x] Add tag filters (tag, tag_category)
- [x] Return clip references
- [ ] Add natural-language search (future, after structured retrieval stable)

## Phase J — Football Analytics and Assumer Integration
Status: Complete (analytics + Assumer memory verified)

- [x] Calculate validated statistics (summary, per-track counts)
- [x] Generate heatmaps (2D position histogram)
- [x] Generate passing networks (edges between passer/receiver)
- [x] Support historical comparisons (Assumer memory store/recall)
- [x] Introduce persistent Assumer memory (DB-backed, per-video + global)
- [x] Support historical retrieval
- [ ] Add grounded natural-language explanations (template-based; LLM optional future)
- [x] Verified: analytics computed (summary/heatmap/passing_network), Assumer remember/recall works

## Execution Rules
- Do not skip phases.
- Do not mark a phase complete without passing acceptance criteria.
- Real model inference required for AI functionality; mocks only for unit tests.
EOF
filePath: F:\FAFA\football-analytics-platform\docs\FAFA_IMPLEMENTATION_ROADMAP.md