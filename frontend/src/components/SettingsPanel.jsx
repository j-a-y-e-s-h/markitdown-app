import React, { useState } from 'react';
import { Eye, EyeOff, Settings, Sparkles, HelpCircle } from 'lucide-react';

export default function SettingsPanel({ settings, onSettingsChange }) {
  const [showKey, setShowKey] = useState(false);

  const toggleLLM = (checked) => {
    onSettingsChange({ ...settings, llmEnabled: checked });
  };

  const handleApiKeyChange = (e) => {
    onSettingsChange({ ...settings, apiKey: e.target.value });
  };

  const handleModelChange = (e) => {
    onSettingsChange({ ...settings, model: e.target.value });
  };

  return (
    <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '2rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.25rem' }}>
        <Settings size={20} style={{ color: 'var(--primary)' }} />
        <h2 style={{ fontSize: '1.1rem' }}>Conversion Settings</h2>
      </div>

      <div style={{ 
        display: 'flex', 
        alignItems: 'center', 
        justifyContent: 'space-between',
        padding: '0.75rem',
        background: 'rgba(255,255,255,0.02)',
        borderRadius: 'var(--radius-sm)',
        marginBottom: '1.25rem',
        border: '1px solid var(--border-color)'
      }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Sparkles size={16} style={{ color: 'var(--accent)' }} />
            <span style={{ fontWeight: '500', fontSize: '0.95rem' }}>AI-Powered Parsing (LLM)</span>
          </div>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Uses GPT-4o for OCR, transcripts, & charts.
          </span>
        </div>
        <label className="toggle-switch">
          <input 
            type="checkbox" 
            checked={settings.llmEnabled}
            onChange={(e) => toggleLLM(e.target.checked)}
          />
          <span className="toggle-slider"></span>
        </label>
      </div>

      {settings.llmEnabled && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', animation: 'slideIn 0.2s ease-out' }}>
          <div className="form-group">
            <label className="form-label">OpenAI API Key</label>
            <div style={{ position: 'relative' }}>
              <input 
                type={showKey ? "text" : "password"} 
                className="form-input" 
                placeholder="sk-proj-..."
                value={settings.apiKey}
                onChange={handleApiKeyChange}
                style={{ paddingRight: '2.5rem' }}
              />
              <button 
                type="button"
                onClick={() => setShowKey(!showKey)}
                style={{
                  position: 'absolute',
                  right: '0.75rem',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-muted)',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center'
                }}
              >
                {showKey ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Your API Key is only used locally to compile the conversion requests.
            </p>
          </div>

          <div className="form-group">
            <label className="form-label">OpenAI Model</label>
            <select 
              className="form-input" 
              value={settings.model} 
              onChange={handleModelChange}
              style={{ background: 'var(--bg-base)', color: 'var(--text-primary)' }}
            >
              <option value="gpt-4o">gpt-4o (Recommended for complex charts/OCR)</option>
              <option value="gpt-4o-mini">gpt-4o-mini (Faster, cost-efficient)</option>
            </select>
          </div>
        </div>
      )}
    </div>
  );
}
