# FAFA Data Contracts

## Identifiers
- `match_id`: string
- `video_id`: string
- `frame_id`: string
- `detection_id`: string
- `track_id`: string (temporary, video-local; NOT a permanent player identity)
- `global_player_id`: nullable string (resolved player record)
- `event_id`: string
- `clip_id`: string
- `job_id`: string

## Time
- Video-relative timestamps in seconds (float), preserved from original extraction.
- Original frame numbers preserved.
- Original video metadata preserved.
- Match-period info when available.
- Never replace source timestamps with sampled-frame indices.

## Coordinates
- Image coordinates: pixels (bounding boxes within image dimensions).
- Pitch coordinates: metres (nullable until calibration).
- Pitch origin and orientation documented per calibration.
- Bounding boxes remain within image dimensions.

## Confidence
- Range 0.0–1.0. Not equivalent to verified accuracy.

## Event Status
- `candidate` | `validated` | `rejected`
- Use validated string values or DB enums consistently.

## Event Participants
- Preserve both source `track_id` and resolved `global_player_id` (if known).
- An event may contain multiple participants.

## Event Evidence
Each event references supporting evidence: detection IDs, track IDs, frame IDs, ball observations, position observations, relevant time intervals, model versions.

## Detection Contract (implemented)
```json
{
  "detection_id": "det_...",
  "video_id": "match_...",
  "frame_id": "frame_...",
  "frame_number": 120,
  "timestamp_seconds": 4.8,
  "class_id": 0,
  "class_name": "person",
  "confidence": 0.91,
  "bbox": { "x_min": 240, "y_min": 120, "x_max": 310, "y_max": 520 },
  "image_width": 1280,
  "image_height": 720,
  "normalized_bbox": { "x_center": ..., "y_center": ..., "width": ..., "height": ... }
}
```

## Tracking & Identity (future modules)
- `track_id` is temporary and video-local.
- `global_player_id` is a resolved player record.
- A track may have no resolved global player ID.
- Identity predictions include confidence and provenance.
- Identity supports unresolved/ambiguous states.

## Shared Schemas
- `shared/data_contracts/observation.schema.json`
- `shared/data_contracts/event.schema.json`
- `shared/data_contracts/identity.schema.json`
EOF
filePath: F:\FAFA\football-analytics-platform\docs\FAFA_DATA_CONTRACTS.md