/**
 * SASRS API client.
 * Typed HTTP client for the FastAPI backend.
 */

import type {
  VideoResponse,
  VideoUploadResponse,
  EventResponse,
  DecisionResponse,
  ReviewRequest,
} from '../types';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  // Videos
  uploadVideo: async (file: File): Promise<VideoUploadResponse> => {
    const form = new FormData();
    form.append('file', file);
    const res = await fetch(`${API_BASE}/videos/upload`, {
      method: 'POST',
      body: form,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail);
    }
    return res.json();
  },

  listVideos: () =>
    request<{ videos: VideoResponse[]; total: number }>('/videos'),

  getVideo: (id: string) =>
    request<VideoResponse>(`/videos/${id}`),

  processVideo: (id: string) =>
    request<{ message: string; video_id: string; status: string }>(
      `/videos/${id}/process`,
      { method: 'POST' }
    ),

  getVideoStatus: (id: string) =>
    request<{
      id: string;
      status: string;
      processing_fps: number | null;
      calibration_confidence: number | null;
      total_events: number;
      total_decisions: number;
    }>(`/videos/${id}/status`),

  // Events
  getEvents: (videoId: string) =>
    request<{ events: EventResponse[]; total: number }>(
      `/videos/${videoId}/events`
    ),

  // Decisions
  getDecisions: (videoId: string, tier?: string) => {
    const params = tier ? `?confidence_tier=${tier}` : '';
    return request<{ decisions: DecisionResponse[]; total: number }>(
      `/videos/${videoId}/decisions${params}`
    );
  },

  // Reviews
  submitReview: (decisionId: string, review: ReviewRequest) =>
    request<unknown>(`/decisions/${decisionId}/review`, {
      method: 'POST',
      body: JSON.stringify(review),
    }),

  // Storage URLs
  getStorageUrl: (path: string) =>
    `${API_BASE.replace('/api', '')}/storage/${path}`,
};
