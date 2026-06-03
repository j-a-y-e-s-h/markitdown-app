import React, { useState, useRef } from 'react';
import { UploadCloud, FileText, CheckCircle2, AlertTriangle } from 'lucide-react';

export default function DropZone({ onFileSelect, selectedFile, isConverting }) {
  const [isDragActive, setIsDragActive] = useState(false);
  const fileInputRef = useRef(null);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setIsDragActive(true);
    } else if (e.type === "dragleave") {
      setIsDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      onFileSelect(file);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      onFileSelect(e.target.files[0]);
    }
  };

  const onButtonClick = () => {
    fileInputRef.current.click();
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div 
      className={`dropzone-container ${isDragActive ? 'is-drag-active pulsing-border' : ''}`}
      onDragEnter={handleDrag}
      onDragOver={handleDrag}
      onDragLeave={handleDrag}
      onDrop={handleDrop}
      onClick={onButtonClick}
    >
      <input 
        ref={fileInputRef}
        type="file" 
        style={{ display: 'none' }} 
        onChange={handleFileChange}
        disabled={isConverting}
      />
      
      {selectedFile ? (
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.5rem' }}>
          <FileText size={48} className="cyan-gradient-text" style={{ color: 'var(--accent)' }} />
          <h3 style={{ fontSize: '1.1rem', wordBreak: 'break-all', padding: '0 1rem' }}>{selectedFile.name}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
            Size: {formatFileSize(selectedFile.size)}
          </p>
          <div style={{ 
            display: 'flex', 
            alignItems: 'center', 
            gap: '0.25rem', 
            fontSize: '0.85rem', 
            color: 'var(--accent)', 
            marginTop: '0.5rem',
            background: 'var(--accent-glow)',
            padding: '0.25rem 0.75rem',
            borderRadius: 'var(--radius-full)'
          }}>
            <CheckCircle2 size={14} /> Ready for conversion
          </div>
        </div>
      ) : (
        <>
          <UploadCloud size={56} className="dropzone-icon" />
          <div>
            <h3 style={{ fontSize: '1.2rem', marginBottom: '0.25rem' }}>Drag & Drop file to convert</h3>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
              Supports PDF, Word, PowerPoint, Excel, Zip, Images, Audio, HTML
            </p>
          </div>
          <button 
            type="button" 
            className="btn btn-secondary" 
            disabled={isConverting}
            style={{ pointerEvents: 'none' }} /* Trigger click on parent container instead */
          >
            Browse Files
          </button>
        </>
      )}
    </div>
  );
}
