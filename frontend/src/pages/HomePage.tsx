/**
 * HomePage — Video upload and list of processed videos.
 */

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import type { VideoResponse } from '../types';

export function HomePage() {
  const [videos, setVideos] = useState<VideoResponse[]>([]);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const loadVideos = useCallback(async () => {
    try {
      const data = await api.listVideos();
      setVideos(data.videos);
    } catch {
      /* empty */
    }
  }, []);

  useEffect(() => { loadVideos(); }, [loadVideos]);

  const handleUpload = async (file: File) => {
    setUploading(true);
    setError(null);
    try {
      const res = await api.uploadVideo(file);
      await loadVideos();
      navigate(`/analysis/${res.id}`);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) handleUpload(file);
  };

  const statusColor = (s: string) => {
    if (s === 'COMPLETED') return 'badge-in';
    if (s === 'PROCESSING') return 'badge-medium';
    if (s === 'FAILED') return 'badge-out';
    return 'badge-uncertain';
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '40px 24px' }}>
      {/* Hero */}
      <div style={{ textAlign: 'center', maxWidth: 700, marginBottom: 48 }} className="animate-fade-in">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 12, marginBottom: 16 }}>
          <div style={{ width: 48, height: 48, borderRadius: '50%', background: 'linear-gradient(135deg, var(--accent-blue), var(--accent-purple))', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 24 }}>
            🎾
          </div>
          <h1 style={{ fontSize: '2.5rem', fontWeight: 900, letterSpacing: '-0.02em' }}>SASRS</h1>
        </div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem', lineHeight: 1.7 }}>
          Smart Automated Sports Referee System — AI-assisted, explainable tennis officiating
        </p>
      </div>

      {/* Upload Zone */}
      <div
        className={`upload-zone glass-card ${dragOver ? 'drag-over' : ''}`}
        style={{ maxWidth: 600, width: '100%', marginBottom: 48 }}
        onDragOver={e => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        onClick={() => {
          const input = document.createElement('input');
          input.type = 'file';
          input.accept = '.mp4,.avi,.mov,.mkv,.webm';
          input.onchange = (e: Event) => {
            const file = (e.target as HTMLInputElement).files?.[0];
            if (file) handleUpload(file);
          };
          input.click();
        }}
      >
        {uploading ? (
          <>
            <div style={{ fontSize: 48, marginBottom: 16 }}>⏳</div>
            <p style={{ color: 'var(--text-secondary)' }}>Uploading video...</p>
          </>
        ) : (
          <>
            <div style={{ fontSize: 48, marginBottom: 16 }}>📹</div>
            <p style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: 8 }}>
              Drop a tennis video here or click to upload
            </p>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
              Supports MP4, AVI, MOV, MKV, WebM
            </p>
          </>
        )}
      </div>

      {error && (
        <div style={{ color: 'var(--accent-red)', marginBottom: 24, fontSize: '0.875rem' }}>
          ⚠ {error}
        </div>
      )}

      {/* Video List */}
      {videos.length > 0 && (
        <div style={{ maxWidth: 800, width: '100%' }}>
          <h2 style={{ marginBottom: 16, fontSize: '1.2rem' }}>Processed Videos</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {videos.map((v, i) => (
              <div
                key={v.id}
                className="glass-card animate-fade-in"
                style={{
                  padding: '16px 20px',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  animationDelay: `${i * 0.05}s`,
                }}
                onClick={() => navigate(`/analysis/${v.id}`)}
              >
                <div>
                  <p style={{ fontWeight: 600 }}>{v.original_filename}</p>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                    {v.duration_seconds ? `${v.duration_seconds.toFixed(1)}s` : '—'} 
                    {v.width && v.height ? ` • ${v.width}×${v.height}` : ''} 
                    {v.fps ? ` • ${v.fps}fps` : ''}
                  </p>
                </div>
                <span className={`badge ${statusColor(v.status)}`}>{v.status}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
