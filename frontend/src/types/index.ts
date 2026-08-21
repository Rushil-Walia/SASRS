/**
 * SASRS TypeScript type definitions.
 * Mirrors the backend Pydantic schemas.
 */

export interface VideoResponse {
  id: string;
  filename: string;
  original_filename: string;
  status: 'UPLOADED' | 'QUEUED' | 'PROCESSING' | 'COMPLETED' | 'FAILED';
  fps: number | null;
  width: number | null;
  height: number | null;
  duration_seconds: number | null;
  total_frames: number | null;
  processing_fps: number | null;
  calibration_confidence: number | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface EventResponse {
  id: string;
  video_id: string;
  event_type: 'BOUNCE' | 'HIT' | 'SERVE' | 'NET_CONTACT';
  frame_id: number;
  timestamp: number;
  court_x: number | null;
  court_y: number | null;
  image_x: number | null;
  image_y: number | null;
  detection_confidence: number | null;
  tracking_confidence: number | null;
  event_confidence: number | null;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
}

export interface DecisionResponse {
  id: string;
  video_id: string;
  event_id: string;
  decision: 'IN' | 'OUT' | 'FAULT' | 'UNCERTAIN' | 'LET' | 'ACE';
  classification: 'CLEARLY_IN' | 'ON_LINE' | 'CLEARLY_OUT' | 'UNCERTAIN' | null;
  rule_id: string;
  explanation: string;
  evidence: Record<string, unknown> | null;
  ball_detection_confidence: number | null;
  tracking_confidence: number | null;
  calibration_confidence: number | null;
  bounce_detection_confidence: number | null;
  rule_confidence: number | null;
  final_confidence: number | null;
  confidence_tier: 'HIGH' | 'MEDIUM' | 'LOW' | null;
  status: 'AI_GENERATED' | 'CONFIRMED' | 'OVERRIDDEN' | 'FLAGGED';
  evidence_frame_path: string | null;
  created_at: string;
}

export interface ReviewRequest {
  reviewer_action: 'CONFIRMED' | 'OVERRIDDEN' | 'FLAGGED';
  human_label?: string;
  feedback?: string;
}

export interface VideoUploadResponse {
  id: string;
  filename: string;
  status: string;
  message: string;
}

export interface WebSocketMessage {
  type: 'DECISION_GENERATED' | 'PROCESSING_PROGRESS' | 'PROCESSING_COMPLETE' | 'ACK';
  timestamp?: number;
  decision?: string;
  confidence?: number;
  progress?: number;
  data?: unknown;
}
