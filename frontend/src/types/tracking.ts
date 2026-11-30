export type TrackingJob = {
  job_id: string;
  video_id: string;
  status: "queued" | "processing" | "completed" | "failed";
  model_name: string;
  confidence_threshold: number;
  tracker_name: string;
  total_frames: number | null;
  processed_frames: number;
  failed_frames: number;
  total_tracks: number;
  unique_track_ids: number;
  processing_device: string | null;
  progress_percentage: number;
  processing_duration_seconds: number | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
};

export type TrackRecord = {
  track_observation_id: string;
  video_id: string;
  frame_id: string;
  frame_number: number;
  timestamp_seconds: number;
  track_id: number;
  class_id: number;
  class_name: string;
  confidence: number;
  bbox: { x_min: number; y_min: number; x_max: number; y_max: number };
  image_width: number;
  image_height: number;
};

export type TrackingResultsPage = { items: TrackRecord[]; offset: number; limit: number; total: number };

export type TrajectoryPoint = { frame_number: number; timestamp_seconds: number; x_center: number; y_center: number; confidence: number };

export type Trajectory = {
  track_id: number;
  class_name: string;
  observations: number;
  first_frame: number;
  last_frame: number;
  first_timestamp: number;
  last_timestamp: number;
  points: TrajectoryPoint[];
};

export type TrackingStartRequest = {
  confidence_threshold: number;
  max_frames?: number | null;
  process_all_frames: boolean;
};