/**
 * AnalysisPage — Main analysis dashboard with 4 panels.
 *
 * Layout:
 * ┌──────────────────────────────────┐
 * │         Header / Back            │
 * ├───────────────────┬──────────────┤
 * │   Video Player    │  Decision    │
 * │                   │  Panel       │
 * ├───────────────────┤              │
 * │   Event Timeline  │  Review      │
 * │                   │  Queue       │
 * └───────────────────┴──────────────┘
 */

import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import type { VideoResponse, EventResponse, DecisionResponse } from '../types';

export function AnalysisPage() {
  const { videoId } = useParams<{ videoId: string }>();
  const navigate = useNavigate();

  const [video, setVideo] = useState<VideoResponse | null>(null);
  const [events, setEvents] = useState<EventResponse[]>([]);
  const [decisions, setDecisions] = useState<DecisionResponse[]>([]);
  const [activeEvent, setActiveEvent] = useState<EventResponse | null>(null);
  const [activeDecision, setActiveDecision] = useState<DecisionResponse | null>(null);
  const [processing, setProcessing] = useState(false);

  const videoRef = useRef<HTMLVideoElement>(null);

  // Load data
  const loadData = useCallback(async () => {
    if (!videoId) return;
    try {
      const v = await api.getVideo(videoId);
      setVideo(v);
      if (v.status === 'COMPLETED') {
        const [evts, decs] = await Promise.all([
          api.getEvents(videoId),
          api.getDecisions(videoId),
        ]);
        setEvents(evts.events);
        setDecisions(decs.decisions);
        if (decs.decisions.length > 0) {
          setActiveDecision(decs.decisions[0]);
          const matchEvent = evts.events.find(e => e.id === decs.decisions[0].event_id);
          if (matchEvent) setActiveEvent(matchEvent);
        }
      }
    } catch { /* empty */ }
  }, [videoId]);

  useEffect(() => { loadData(); }, [loadData]);

  const handleProcess = async () => {
    if (!videoId) return;
    setProcessing(true);
    try {
      await api.processVideo(videoId);
      await loadData();
    } catch { /* empty */ }
    setProcessing(false);
  };

  const seekToEvent = (event: EventResponse) => {
    setActiveEvent(event);
    const dec = decisions.find(d => d.event_id === event.id);
    if (dec) setActiveDecision(dec);
    if (videoRef.current && video?.fps) {
      videoRef.current.currentTime = event.timestamp;
    }
  };

  const handleReview = async (decisionId: string, action: 'CONFIRMED' | 'OVERRIDDEN' | 'FLAGGED') => {
    try {
      await api.submitReview(decisionId, { reviewer_action: action });
      await loadData();
    } catch { /* empty */ }
  };

  const decisionBadge = (d: string) => {
    if (d === 'IN') return 'badge-in';
    if (d === 'OUT') return 'badge-out';
    if (d === 'FAULT') return 'badge-fault';
    return 'badge-uncertain';
  };

  const tierBadge = (t: string | null) => {
    if (t === 'HIGH') return 'badge-high';
    if (t === 'MEDIUM') return 'badge-medium';
    return 'badge-low';
  };

  const eventDot = (type: string) => {
    if (type === 'BOUNCE') return 'bounce';
    if (type === 'HIT') return 'in';
    return 'uncertain';
  };

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60);
    const sec = (s % 60).toFixed(2);
    return `${m.toString().padStart(2, '0')}:${sec.padStart(5, '0')}`;
  };

  const videoUrl = video ? api.getStorageUrl(`videos/${video.filename}`) : '';
  const reviewQueue = decisions.filter(d => d.confidence_tier !== 'HIGH' && d.status === 'AI_GENERATED');

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <header style={{
        display: 'flex', alignItems: 'center', gap: 16, padding: '12px 24px',
        background: 'var(--bg-secondary)', borderBottom: '1px solid var(--border-subtle)',
      }}>
        <button className="btn btn-outline btn-sm" onClick={() => navigate('/')}>← Back</button>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 20 }}>🎾</span>
          <h3 style={{ fontWeight: 700 }}>SASRS</h3>
        </div>
        <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
          {video?.original_filename || ''}
        </span>
        <div style={{ flex: 1 }} />
        {video?.status === 'UPLOADED' && (
          <button className="btn btn-primary" onClick={handleProcess} disabled={processing}>
            {processing ? '⏳ Processing...' : '▶ Analyze Video'}
          </button>
        )}
        {video?.status === 'COMPLETED' && (
          <span className="badge badge-in">✓ Analysis Complete</span>
        )}
        {video?.status === 'PROCESSING' && (
          <span className="badge badge-medium">⏳ Processing</span>
        )}
      </header>

      {/* Main Content */}
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 380px', gap: 0 }}>
        {/* Left Column: Video + Timeline */}
        <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          {/* Video Player */}
          <div className="video-container" style={{ margin: 16, marginBottom: 0 }}>
            {video && (
              <video
                ref={videoRef}
                src={videoUrl}
                controls
                style={{ width: '100%', maxHeight: '55vh', objectFit: 'contain', background: '#000' }}
              />
            )}
          </div>

          {/* Event Timeline */}
          <div className="glass-card" style={{ margin: 16, flex: 1, overflow: 'auto', minHeight: 200 }}>
            <div style={{ padding: '16px 20px', borderBottom: '1px solid var(--border-subtle)' }}>
              <h4>📋 Event Timeline</h4>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>{events.length} events detected</p>
            </div>
            <ul className="event-list">
              {events.map(event => {
                const dec = decisions.find(d => d.event_id === event.id);
                return (
                  <li
                    key={event.id}
                    className={`event-item animate-slide-in ${activeEvent?.id === event.id ? 'active' : ''}`}
                    onClick={() => seekToEvent(event)}
                  >
                    <span className={`event-dot ${dec ? decisionBadge(dec.decision).replace('badge-', '') : eventDot(event.event_type)}`} />
                    <div style={{ flex: 1 }}>
                      <span style={{ fontWeight: 600, fontSize: '0.85rem' }}>{event.event_type}</span>
                      {dec && <span className={`badge ${decisionBadge(dec.decision)}`} style={{ marginLeft: 8 }}>{dec.decision}</span>}
                    </div>
                    <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem', fontFamily: 'monospace' }}>
                      {formatTime(event.timestamp)}
                    </span>
                  </li>
                );
              })}
              {events.length === 0 && (
                <li style={{ padding: '32px 20px', textAlign: 'center', color: 'var(--text-muted)' }}>
                  {video?.status === 'COMPLETED' ? 'No events detected' : 'Process the video to detect events'}
                </li>
              )}
            </ul>
          </div>
        </div>

        {/* Right Column: Decision Panel + Review Queue */}
        <div style={{ borderLeft: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', overflow: 'auto' }}>
          {/* Decision Panel */}
          <div className="decision-panel" style={{ borderBottom: '1px solid var(--border-subtle)' }}>
            <h4 style={{ marginBottom: 16, color: 'var(--text-secondary)' }}>⚖️ Current Decision</h4>
            {activeDecision ? (
              <div className="animate-fade-in">
                <div className={`decision-label ${activeDecision.decision.toLowerCase()}`} style={{ marginBottom: 12 }}>
                  {activeDecision.decision}
                </div>
                {activeDecision.classification && (
                  <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: 16 }}>
                    {activeDecision.classification.replace(/_/g, ' ')}
                  </p>
                )}

                {/* Confidence */}
                <div style={{ marginBottom: 16 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Confidence</span>
                    <span className={`badge ${tierBadge(activeDecision.confidence_tier)}`}>
                      {activeDecision.confidence_tier} — {((activeDecision.final_confidence ?? 0) * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="confidence-bar">
                    <div
                      className={`confidence-fill ${(activeDecision.confidence_tier ?? 'low').toLowerCase()}`}
                      style={{ width: `${(activeDecision.final_confidence ?? 0) * 100}%` }}
                    />
                  </div>
                </div>

                {/* Confidence Breakdown */}
                <div style={{ marginBottom: 16 }}>
                  {[
                    ['Ball Detection', activeDecision.ball_detection_confidence],
                    ['Tracking', activeDecision.tracking_confidence],
                    ['Calibration', activeDecision.calibration_confidence],
                    ['Bounce Detection', activeDecision.bounce_detection_confidence],
                    ['Rule', activeDecision.rule_confidence],
                  ].map(([label, val]) => (
                    <div key={label as string} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', marginBottom: 4 }}>
                      <span style={{ color: 'var(--text-muted)' }}>{label as string}</span>
                      <span style={{ fontFamily: 'monospace' }}>{((val as number ?? 0) * 100).toFixed(0)}%</span>
                    </div>
                  ))}
                </div>

                {/* Rule */}
                <div style={{ fontSize: '0.8rem', marginBottom: 12 }}>
                  <span style={{ color: 'var(--text-muted)' }}>Rule: </span>
                  <span style={{ color: 'var(--accent-blue)', fontFamily: 'monospace' }}>{activeDecision.rule_id}</span>
                </div>

                {/* Explanation */}
                <div className="glass-card" style={{ padding: 12, fontSize: '0.85rem', lineHeight: 1.6 }}>
                  <p style={{ color: 'var(--text-secondary)' }}>{activeDecision.explanation}</p>
                </div>

                {/* Evidence Frame */}
                {activeDecision.evidence_frame_path && (
                  <div style={{ marginTop: 12 }}>
                    <img
                      src={api.getStorageUrl(activeDecision.evidence_frame_path)}
                      alt="Evidence frame"
                      style={{ width: '100%', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}
                    />
                  </div>
                )}
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                Select an event to view the decision
              </p>
            )}
          </div>

          {/* Review Queue */}
          <div style={{ padding: 20, flex: 1, overflow: 'auto' }}>
            <h4 style={{ marginBottom: 12, color: 'var(--text-secondary)' }}>
              🔍 Review Queue
              {reviewQueue.length > 0 && (
                <span className="badge badge-medium" style={{ marginLeft: 8 }}>{reviewQueue.length}</span>
              )}
            </h4>
            {reviewQueue.map(dec => (
              <div key={dec.id} className="glass-card animate-slide-in" style={{ padding: 14, marginBottom: 10 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                  <span className={`badge ${decisionBadge(dec.decision)}`}>{dec.decision}</span>
                  <span className={`badge ${tierBadge(dec.confidence_tier)}`}>
                    {((dec.final_confidence ?? 0) * 100).toFixed(0)}%
                  </span>
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: 10, lineHeight: 1.5 }}>
                  {dec.explanation.substring(0, 120)}...
                </p>
                <div style={{ display: 'flex', gap: 6 }}>
                  <button className="btn btn-success btn-sm" onClick={() => handleReview(dec.id, 'CONFIRMED')}>✓ Confirm</button>
                  <button className="btn btn-danger btn-sm" onClick={() => handleReview(dec.id, 'OVERRIDDEN')}>✗ Override</button>
                  <button className="btn btn-outline btn-sm" onClick={() => handleReview(dec.id, 'FLAGGED')}>🚩 Flag</button>
                </div>
              </div>
            ))}
            {reviewQueue.length === 0 && (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>No items need review</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
