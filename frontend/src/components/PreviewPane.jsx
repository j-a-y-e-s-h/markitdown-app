import React, { useState } from 'react';
import { Copy, Download, Trash2, Eye, Code, FileText, Check, Cpu, AlertCircle, AlertTriangle, ShieldCheck } from 'lucide-react';
import { marked } from 'marked';

export default function PreviewPane({ 
  result, 
  isConverting, 
  onClear, 
  onMarkdownChange 
}) {
  const [activeTab, setActiveTab] = useState('rich'); // 'rich' | 'raw' | 'quality'
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!result || !result.markdown) return;
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(result.markdown);
      } else {
        // Fallback for non-secure HTTP or iframe sandbox environments
        const textarea = document.createElement('textarea');
        textarea.value = result.markdown;
        textarea.style.position = 'fixed';
        textarea.style.opacity = '0';
        document.body.appendChild(textarea);
        textarea.select();
        const successful = document.execCommand('copy');
        document.body.removeChild(textarea);
        if (!successful) throw new Error('execCommand copy returned false');
      }
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy text: ', err);
    }
  };

  const handleDownload = () => {
    if (!result || !result.markdown) return;
    const blob = new Blob([result.markdown], { type: 'text/markdown;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    
    // Get file basename without extension
    const baseName = result.filename.substring(0, result.filename.lastIndexOf('.')) || result.filename;
    link.href = url;
    link.setAttribute('download', `${baseName}.md`);
    document.body.appendChild(link);
    link.click();
    
    // Tiny delay to ensure browser schedules download before element is cleaned up
    setTimeout(() => {
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    }, 100);
  };

  const formatFileSize = (bytes) => {
    if (!bytes) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  const getScoreColor = (score) => {
    if (score >= 90) return 'var(--success)';
    if (score >= 70) return 'var(--accent)';
    return 'var(--error)';
  };

  const renderRichPreview = () => {
    if (!result || !result.markdown) return null;
    
    // Use marked to parse the markdown into HTML
    const htmlContent = marked.parse(result.markdown, {
      gfm: true,
      breaks: true
    });
    
    return (
      <div 
        className="prose"
        dangerouslySetInnerHTML={{ __html: htmlContent }} 
      />
    );
  };

  const renderQualityReport = () => {
    if (!result || !result.quality_report) return null;
    const report = result.quality_report;

    const hasAnyErrors = 
      report.missing_rows.length > 0 || 
      report.duplicate_rows.length > 0 || 
      report.column_shift_errors.length > 0 || 
      report.calculation_errors.length > 0;

    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', color: 'var(--text-secondary)' }}>
        {/* Scores Grid */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem' }}>
          {[
            { label: 'Overall Score', score: report.overall_score },
            { label: 'Unicode Score', score: report.unicode_score },
            { label: 'Table Score', score: report.table_score },
            { label: 'BOQ Score', score: report.boq_score },
          ].map((item, idx) => (
            <div 
              key={idx} 
              className="glass-panel" 
              style={{ 
                padding: '1.25rem', 
                textAlign: 'center', 
                display: 'flex', 
                flexDirection: 'column', 
                alignItems: 'center', 
                gap: '0.5rem',
                border: item.label === 'Overall Score' ? `1px solid ${getScoreColor(item.score)}` : '1px solid var(--border-color)',
                boxShadow: item.label === 'Overall Score' ? `0 0 10px ${getScoreColor(item.score)}1A` : 'none'
              }}
            >
              <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontWeight: '500' }}>{item.label}</span>
              <span style={{ 
                fontSize: '2rem', 
                fontWeight: '800', 
                color: getScoreColor(item.score),
                fontFamily: 'Outfit, sans-serif'
              }}>
                {item.score}%
              </span>
            </div>
          ))}
        </div>

        {/* Page Metrics Panel */}
        <div className="glass-panel" style={{ padding: '1rem 1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Total Pages:</span>
            <strong style={{ marginLeft: '0.5rem', color: 'var(--text-primary)' }}>{report.pages}</strong>
          </div>
          <div>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Table Rows Extracted:</span>
            <strong style={{ marginLeft: '0.5rem', color: 'var(--text-primary)' }}>{report.rows}</strong>
          </div>
          <div>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>OCR Fallback Pages:</span>
            <strong style={{ marginLeft: '0.5rem', color: report.ocr_pages.length > 0 ? 'var(--accent)' : 'var(--text-primary)' }}>
              {report.ocr_pages.length > 0 ? report.ocr_pages.join(', ') : 'None (Full Digital)'}
            </strong>
          </div>
        </div>

        {/* Validation Errors & logs */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <h4 style={{ color: 'var(--text-primary)', fontWeight: '600', fontSize: '1rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem' }}>
            Diagnostic Report
          </h4>

          {!hasAnyErrors ? (
            <div style={{ 
              display: 'flex', 
              flexDirection: 'column', 
              alignItems: 'center', 
              justifyContent: 'center', 
              padding: '2.5rem 1rem', 
              background: 'var(--success-glow)', 
              borderRadius: 'var(--radius-md)',
              border: '1px solid hsla(145, 80%, 45%, 0.15)',
              textAlign: 'center',
              gap: '0.5rem'
            }}>
              <ShieldCheck size={40} style={{ color: 'var(--success)' }} />
              <strong style={{ color: 'var(--text-primary)' }}>All checks passed successfully!</strong>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', maxWidth: '320px' }}>
                Mathematical computations, unit measures, and serial sequencing are fully consistent.
              </span>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              
              {/* Calculation Errors */}
              {report.calculation_errors.length > 0 && (
                <div className="glass-panel" style={{ borderLeft: '4px solid var(--error)', overflow: 'hidden' }}>
                  <div style={{ background: 'var(--error-glow)', padding: '0.5rem 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <AlertTriangle size={16} style={{ color: 'var(--error)' }} />
                    <strong style={{ color: 'var(--text-primary)', fontSize: '0.9rem' }}>Calculation Failures ({report.calculation_errors.length})</strong>
                  </div>
                  <ul style={{ padding: '0.75rem 1.25rem', listStyleType: 'disc', fontSize: '0.85rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {report.calculation_errors.map((err, idx) => (
                      <li key={idx}>{err}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Missing Rows */}
              {report.missing_rows.length > 0 && (
                <div className="glass-panel" style={{ borderLeft: '4px solid var(--accent)', overflow: 'hidden' }}>
                  <div style={{ background: 'var(--accent-glow)', padding: '0.5rem 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <AlertCircle size={16} style={{ color: 'var(--accent)' }} />
                    <strong style={{ color: 'var(--text-primary)', fontSize: '0.9rem' }}>Missing Items / Gaps ({report.missing_rows.length})</strong>
                  </div>
                  <ul style={{ padding: '0.75rem 1.25rem', listStyleType: 'disc', fontSize: '0.85rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {report.missing_rows.map((err, idx) => (
                      <li key={idx}>{err}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Duplicate Rows */}
              {report.duplicate_rows.length > 0 && (
                <div className="glass-panel" style={{ borderLeft: '4px solid var(--text-muted)', overflow: 'hidden' }}>
                  <div style={{ background: 'rgba(255,255,255,0.02)', padding: '0.5rem 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <AlertCircle size={16} style={{ color: 'var(--text-muted)' }} />
                    <strong style={{ color: 'var(--text-primary)', fontSize: '0.9rem' }}>Duplicate Items ({report.duplicate_rows.length})</strong>
                  </div>
                  <ul style={{ padding: '0.75rem 1.25rem', listStyleType: 'disc', fontSize: '0.85rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {report.duplicate_rows.map((err, idx) => (
                      <li key={idx}>{err}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Column Drift / UOM errors */}
              {report.column_shift_errors.length > 0 && (
                <div className="glass-panel" style={{ borderLeft: '4px solid var(--text-muted)', overflow: 'hidden' }}>
                  <div style={{ background: 'rgba(255,255,255,0.02)', padding: '0.5rem 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <AlertCircle size={16} style={{ color: 'var(--text-muted)' }} />
                    <strong style={{ color: 'var(--text-primary)', fontSize: '0.9rem' }}>Column Shifts & Alignments ({report.column_shift_errors.length})</strong>
                  </div>
                  <ul style={{ padding: '0.75rem 1.25rem', listStyleType: 'disc', fontSize: '0.85rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {report.column_shift_errors.map((err, idx) => (
                      <li key={idx}>{err}</li>
                    ))}
                  </ul>
                </div>
              )}

            </div>
          )}
        </div>
      </div>
    );
  };

  // Welcome state when nothing is loaded and not converting
  if (!result && !isConverting) {
    return (
      <div className="glass-panel-glow" style={{ 
        display: 'flex', 
        flexDirection: 'column', 
        alignItems: 'center', 
        justifyContent: 'center', 
        flex: 1, 
        padding: '3rem',
        textAlign: 'center',
        color: 'var(--text-muted)',
        minHeight: '400px'
      }}>
        <FileText size={64} style={{ marginBottom: '1rem', opacity: 0.3 }} />
        <h3 style={{ fontSize: '1.25rem', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>No conversion output yet</h3>
        <p style={{ maxWidth: '320px', fontSize: '0.9rem' }}>
          Select or drag a file in the upload zone to begin converting it into high-fidelity markdown format.
        </p>
      </div>
    );
  }

  const isMarkdownEmpty = result && result.success && (!result.markdown || !result.markdown.trim());

  return (
    <div className="glass-panel-glow" style={{ display: 'flex', flexDirection: 'column', flex: 1, minHeight: '500px' }}>
      <div className="panel-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          {isConverting ? (
            <h3 style={{ fontSize: '1.1rem' }}>Converting file...</h3>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <h3 style={{ fontSize: '1.1rem', wordBreak: 'break-all', maxWidth: '300px' }}>
                {result.filename}
              </h3>
              {result.success && (
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.25rem', marginTop: '0.1rem' }}>
                  <Cpu size={12} /> {formatFileSize(result.filesize)} converted in {result.conversion_time_seconds}s
                </span>
              )}
            </div>
          )}
        </div>

        {result && result.success && !isConverting && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div className="tab-container">
              <button 
                className={`tab-btn ${activeTab === 'rich' ? 'active' : ''}`}
                onClick={() => setActiveTab('rich')}
                disabled={isMarkdownEmpty}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', justifyContent: 'center' }}>
                  <Eye size={14} /> Rich Preview
                </div>
              </button>
              <button 
                className={`tab-btn ${activeTab === 'raw' ? 'active' : ''}`}
                onClick={() => setActiveTab('raw')}
                disabled={isMarkdownEmpty}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', justifyContent: 'center' }}>
                  <Code size={14} /> Markdown
                </div>
              </button>
              {result && result.quality_report && (
                <button 
                  className={`tab-btn ${activeTab === 'quality' ? 'active' : ''}`}
                  onClick={() => setActiveTab('quality')}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', justifyContent: 'center' }}>
                    <FileText size={14} style={{ color: getScoreColor(result.quality_report.overall_score) }} /> Quality Report
                  </div>
                </button>
              )}
            </div>

            <button 
              className="btn btn-secondary" 
              onClick={handleCopy}
              title="Copy to clipboard"
              style={{ padding: '0.5rem', borderRadius: 'var(--radius-sm)' }}
              disabled={isMarkdownEmpty}
            >
              {copied ? <Check size={16} style={{ color: 'var(--success)' }} /> : <Copy size={16} />}
            </button>

            <button 
              className="btn btn-secondary" 
              onClick={handleDownload}
              title="Download Markdown file"
              style={{ padding: '0.5rem', borderRadius: 'var(--radius-sm)' }}
              disabled={isMarkdownEmpty}
            >
              <Download size={16} />
            </button>

            <button 
              className="btn btn-secondary" 
              onClick={onClear}
              title="Clear results"
              style={{ padding: '0.5rem', borderRadius: 'var(--radius-sm)', borderColor: 'rgba(239, 68, 68, 0.2)' }}
            >
              <Trash2 size={16} style={{ color: 'var(--error)' }} />
            </button>
          </div>
        )}
      </div>

      <div className="panel-body" style={{ flex: 1, minHeight: 0 }}>
        {isConverting ? (
          <div style={{ 
            display: 'flex', 
            flexDirection: 'column', 
            alignItems: 'center', 
            justifyContent: 'center', 
            height: '100%',
            color: 'var(--text-secondary)',
            gap: '1rem',
            padding: '4rem 0'
          }}>
            <div style={{
              width: '40px',
              height: '40px',
              border: '3px solid var(--border-color)',
              borderTopColor: 'var(--accent)',
              borderRadius: '50%',
              animation: 'spin 1s linear infinite'
            }} />
            <div style={{ textAlign: 'center' }}>
              <p style={{ fontWeight: '500', marginBottom: '0.25rem' }}>Processing document...</p>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Converting to Markdown structure</p>
            </div>
          </div>
        ) : result && !result.success ? (
          <div style={{ 
            padding: '2rem', 
            background: 'var(--error-glow)', 
            border: '1px solid rgba(239, 68, 68, 0.2)', 
            borderRadius: 'var(--radius-md)',
            color: 'hsl(350, 85%, 65%)'
          }}>
            <h4 style={{ fontWeight: '600', marginBottom: '0.5rem' }}>Conversion Failed</h4>
            <p style={{ fontSize: '0.9rem', whiteSpace: 'pre-wrap', fontFamily: 'monospace' }}>{result.error}</p>
          </div>
        ) : result && result.success ? (
          activeTab === 'quality' ? (
            renderQualityReport()
          ) : isMarkdownEmpty ? (
            <div style={{ 
              display: 'flex', 
              flexDirection: 'column', 
              alignItems: 'center', 
              justifyContent: 'center', 
              height: '100%',
              padding: '2rem', 
              textAlign: 'center',
              color: 'var(--text-secondary)'
            }}>
              <AlertCircle size={48} style={{ color: 'var(--accent)', marginBottom: '1rem' }} />
              <h4 style={{ fontWeight: '600', marginBottom: '0.5rem', color: 'var(--text-primary)', fontSize: '1.1rem' }}>
                No Text Extracted
              </h4>
              <p style={{ fontSize: '0.9rem', maxWidth: '380px', color: 'var(--text-muted)', marginBottom: '1.5rem', lineHeight: '1.6' }}>
                Microsoft MarkItDown converted the file, but found no readable text. This usually happens with scanned PDFs, architectural drawings, maps, or audio recordings.
              </p>
              <div style={{
                background: 'var(--bg-base)',
                border: '1px solid var(--border-color)',
                padding: '1rem',
                borderRadius: 'var(--radius-md)',
                fontSize: '0.85rem',
                maxWidth: '440px',
                textAlign: 'left',
                boxShadow: 'var(--shadow-sm)'
              }}>
                <span style={{ color: 'var(--accent)', fontWeight: '600', display: 'block', marginBottom: '0.25rem' }}>💡 How to fix:</span>
                Enable <strong style={{ color: 'var(--text-primary)' }}>AI-Powered Parsing (LLM)</strong> in the settings panel and provide your OpenAI API key to run layout OCR and transcribe visual content.
              </div>
            </div>
          ) : activeTab === 'rich' ? (
            renderRichPreview()
          ) : (
            <textarea
              className="form-input"
              value={result.markdown}
              onChange={(e) => onMarkdownChange(e.target.value)}
              style={{
                fontFamily: "'Fira Code', monospace",
                fontSize: '0.9rem',
                lineHeight: '1.6',
                height: '100%',
                resize: 'none',
                background: 'rgba(0, 0, 0, 0.15)',
                border: 'none',
                padding: '0.5rem'
              }}
            />
          )
        ) : null}
      </div>
    </div>
  );
}
