import React from 'react';
import { History, FileText, Trash, Trash2, Cpu, FileJson, Sparkles } from 'lucide-react';

export default function HistorySidebar({ 
  history, 
  onSelectHistory, 
  onDeleteHistory, 
  onClearHistory,
  activeId 
}) {
  
  const formatTime = (timestamp) => {
    const elapsed = Date.now() - timestamp;
    if (elapsed < 60000) return 'Just now';
    const mins = Math.floor(elapsed / 60000);
    if (mins < 60) return `${mins}m ago`;
    const hours = Math.floor(mins / 60);
    if (hours < 24) return `${hours}h ago`;
    return new Date(timestamp).toLocaleDateString();
  };

  const formatFileSize = (bytes) => {
    if (!bytes) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  return (
    <div className="sidebar">
      {/* Branding Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '2.5rem', marginTop: '0.5rem' }}>
        <div style={{
          background: 'linear-gradient(135deg, var(--primary) 0%, var(--accent) 100%)',
          width: '38px',
          height: '38px',
          borderRadius: '10px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 4px 12px var(--primary-glow)'
        }}>
          <FileJson size={20} style={{ color: '#fff' }} />
        </div>
        <div>
          <h1 style={{ fontSize: '1.25rem', fontWeight: '800', letterSpacing: '-0.02em', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
            MarkItDown <span style={{ color: 'var(--accent)', fontSize: '0.9rem', fontWeight: '500' }}>UI</span>
          </h1>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Local Document Parser</p>
        </div>
      </div>

      {/* History Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-secondary)' }}>
          <History size={16} />
          <span style={{ fontSize: '0.9rem', fontWeight: '600' }}>Recent Conversions</span>
        </div>
        {history.length > 0 && (
          <button 
            onClick={onClearHistory}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-muted)',
              cursor: 'pointer',
              fontSize: '0.75rem',
              display: 'flex',
              alignItems: 'center',
              gap: '0.25rem'
            }}
            title="Clear all history"
            onMouseEnter={(e) => e.target.style.color = 'var(--error)'}
            onMouseLeave={(e) => e.target.style.color = 'var(--text-muted)'}
          >
            Clear All
          </button>
        )}
      </div>

      {/* History List */}
      <div style={{ flex: 1, overflowY: 'auto', margin: '0 -0.5rem', padding: '0 0.5rem' }}>
        {history.length === 0 ? (
          <div style={{ 
            padding: '2rem 1rem', 
            textAlign: 'center', 
            color: 'var(--text-muted)', 
            fontSize: '0.85rem',
            border: '1px dashed var(--border-color)',
            borderRadius: 'var(--radius-md)',
            marginTop: '0.5rem'
          }}>
            <FileText size={24} style={{ margin: '0 auto 0.5rem', opacity: 0.2 }} />
            No history yet
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {history.map((item) => (
              <div 
                key={item.id}
                className={`history-item ${activeId === item.id ? 'active' : ''}`}
                onClick={() => onSelectHistory(item)}
                style={{ position: 'relative', paddingRight: '2rem' }}
              >
                <div style={{ 
                  fontWeight: '500', 
                  fontSize: '0.85rem', 
                  color: activeId === item.id ? 'var(--text-primary)' : 'var(--text-secondary)',
                  whiteSpace: 'nowrap',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis'
                }}>
                  {item.filename}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', justifyItems: 'center', gap: '0.5rem', fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                  <span>{formatTime(item.timestamp)}</span>
                  <span>•</span>
                  <span>{formatFileSize(item.filesize)}</span>
                  {item.llmEnabled && (
                    <Sparkles size={10} style={{ color: 'var(--accent)' }} title="AI Assisted" />
                  )}
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteHistory(item.id);
                  }}
                  style={{
                    position: 'absolute',
                    right: '0.5rem',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    background: 'transparent',
                    border: 'none',
                    color: 'var(--text-muted)',
                    cursor: 'pointer',
                    padding: '0.25rem',
                    borderRadius: '4px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.color = 'var(--error)';
                    e.currentTarget.style.background = 'rgba(239, 68, 68, 0.1)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.color = 'var(--text-muted)';
                    e.currentTarget.style.background = 'transparent';
                  }}
                  title="Remove from history"
                >
                  <Trash size={12} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Footer / Info */}
      <div style={{ 
        borderTop: '1px solid var(--border-color)', 
        paddingTop: '1rem', 
        marginTop: '1.5rem',
        fontSize: '0.75rem',
        color: 'var(--text-muted)',
        display: 'flex',
        flexDirection: 'column',
        gap: '0.25rem'
      }}>
        <div>Powered by Microsoft MarkItDown</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
          <div style={{ width: '6px', height: '6px', borderRadius: '50%', backgroundColor: 'var(--success)' }} />
          Local API Server online
        </div>
      </div>
    </div>
  );
}
