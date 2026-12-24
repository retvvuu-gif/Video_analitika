export interface HealthResponse {
  status: string
  model: string
  ffmpeg_available: boolean
  demo_available: boolean
}

export interface ObjectClassMeta {
  id: number
  key: string
  label: string
  color: string
}

export interface ClassesConfig {
  default_confidence: number
  default_classes: string[]
  classes: ObjectClassMeta[]
}

export interface NormalizedPoint {
  x: number
  y: number
}

export type RoiType = 'line' | 'zone'
export type RoiMode = 'none' | RoiType

export interface RoiConfig {
  type: RoiType
  name: string
  points: NormalizedPoint[]
}

export interface VideoInfo {
  id: string
  filename: string
  is_demo: boolean
  width: number
  height: number
  fps: number
  frame_count: number
  duration_sec: number
  preview_url: string
  created_at: string
}

export type JobStatus = 'queued' | 'processing' | 'completed' | 'failed'
export type ExportFormat = 'json' | 'csv'
export type ActiveTab = 'setup' | 'results'

export interface JobConfigSnapshot {
  classes: string[]
  confidence: number
  enable_tracking: boolean
  frame_stride: number
  roi: RoiConfig | null
}

export interface VideoMeta {
  width: number
  height: number
  fps: number
  frame_count: number
  duration_sec: number
  preview_url: string
  output_video_url: string
}

export interface ClassStatsRow {
  key: string
  label: string
  color: string
  frame_detections: number
  unique_tracks: number | null
  roi_count: number | null
  avg_confidence: number
}

export interface TimelinePoint {
  second: number
  total_detections: number
  unique_active: number | null
  roi_cumulative: number | null
  by_class: Record<string, number>
}

export interface TrackRow {
  track_id: number
  class_key: string
  class_label: string
  first_sec: number
  last_sec: number
  frames_seen: number
  max_confidence: number
  crossed_roi: boolean
  roi_direction: 'in' | 'out' | 'zone' | null
}

export interface JobStats {
  frames_processed: number
  total_frame_detections: number
  total_unique_tracks: number | null
  roi_unique_count: number | null
  roi_crossings_in: number | null
  roi_crossings_out: number | null
  peak_objects_in_frame: number
  peak_timestamp_sec: number
  avg_objects_per_frame: number
  by_class: ClassStatsRow[]
  timeline: TimelinePoint[]
  tracks: TrackRow[]
}

export interface JobSummary {
  id: string
  video_id: string
  filename: string
  is_demo: boolean
  status: JobStatus
  progress: number
  error_message: string | null
  created_at: string
  completed_at: string | null
  total_frame_detections: number | null
  total_unique_tracks: number | null
  roi_unique_count: number | null
  roi_type: RoiType | null
}

export interface JobDetail {
  id: string
  video_id: string
  filename: string
  is_demo: boolean
  status: JobStatus
  progress: number
  error_message: string | null
  created_at: string
  started_at: string | null
  completed_at: string | null
  processing_time_sec: number | null
  processing_fps: number | null
  config: JobConfigSnapshot
  video_meta: VideoMeta | null
  stats: JobStats | null
}

export interface CreateJobPayload {
  video_id: string
  classes: string[]
  confidence: number
  enable_tracking: boolean
  frame_stride: number
  roi: RoiConfig | null
}

export interface RoiValidationResult {
  valid: boolean
  message: string | null
}

export interface FileValidationResult {
  ok: boolean
  error: string | null
}

export interface StatusMeta {
  label: string
  color: string
  icon: string
}

export interface RoiDirectionMeta {
  label: string
  color: string
}
