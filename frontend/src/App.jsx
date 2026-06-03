import React, { useState, useEffect } from 'react';
import { Sparkles, FileText, Upload, RefreshCw, Plus } from 'lucide-react';
import DropZone from './components/DropZone';
import PreviewPane from './components/PreviewPane';
import SettingsPanel from './components/SettingsPanel';
import HistorySidebar from './components/HistorySidebar';

export default function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [result, setResult] = useState(null);
  const [isConverting, setIsConverting] = useState(false);
  const [toasts, setToasts] = useState([]);
  
  // Load settings from localStorage or defaults
  const [settings, setSettings] = useState(() => {
    const saved = localStorage.getItem('markitdown_settings');
    return saved ? JSON.parse(saved) : {
      llmEnabled: false,
      apiKey: '',
      model: 'gpt-4o'
    };
  });

  // Save settings on change
  useEffect(() => {
    localStorage.setItem('markitdown_settings', JSON.stringify(settings));
  }, [settings]);

  // Load history from localStorage
  const [history, setHistory] = useState(() => {
    const saved = localStorage.getItem('markitdown_history');
    return saved ? JSON.parse(saved) : [];
  });

  // Save history on change
  useEffect(() => {
    localStorage.setItem('markitdown_history', JSON.stringify(history));
  }, [history]);

  const showToast = (message, type = 'success') => {
    const id = Date.now();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3000);
  };

  const handleFileSelect = (file) => {
    setSelectedFile(file);
    // Clear old conversion results when selecting a new file
    setResult(null);
    // Automatically trigger conversion for instant response
    triggerConversion(file);
  };

  const triggerConversion = async (fileToConvert) => {
    if (!fileToConvert) return;
    
    setIsConverting(true);
    showToast(`Converting ${fileToConvert.name}...`, 'success');

    const formData = new FormData();
    formData.append('file', fileToConvert);
    formData.append('llm_enabled', settings.llmEnabled);
    if (settings.llmEnabled && settings.apiKey) {
      formData.append('openai_api_key', settings.apiKey);
      formData.append('openai_model', settings.model);
    }

    try {
      const response = await fetch('/api/convert', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(errorText || 'Server error occurred during conversion.');
      }

      const data = await response.json();
      
      if (data.success) {
        setResult(data);
        showToast('File converted successfully!', 'success');
        
        // Add to history list
        const historyItem = {
          id: Date.now().toString(),
          filename: data.filename,
          filesize: data.filesize,
          markdown: data.markdown,
          timestamp: Date.now(),
          conversion_time_seconds: data.conversion_time_seconds,
          llmEnabled: settings.llmEnabled,
          quality_report: data.quality_report
        };
        setHistory((prev) => [historyItem, ...prev.slice(0, 49)]); // Cap history at 50 items
      } else {
        setResult({
          success: false,
          error: data.error,
          filename: fileToConvert.name
        });
        showToast('Conversion failed. See panel for details.', 'error');
      }
    } catch (error) {
      console.error(error);
      setResult({
        success: false,
        error: error.message || 'Unable to connect to the backend server. Make sure the API server is running on port 8000.',
        filename: fileToConvert.name
      });
      showToast('Connection to API server failed.', 'error');
    } finally {
      setIsConverting(false);
    }
  };

  const handleSelectHistory = (item) => {
    setSelectedFile({
      name: item.filename,
      size: item.filesize,
      fromHistory: true
    });
    setResult({
      success: true,
      filename: item.filename,
      filesize: item.filesize,
      markdown: item.markdown,
      conversion_time_seconds: item.conversion_time_seconds,
      quality_report: item.quality_report
    });
  };

  const handleDeleteHistory = (id) => {
    setHistory((prev) => prev.filter((item) => item.id !== id));
    if (result && result.id === id) {
      setResult(null);
      setSelectedFile(null);
    }
  };

  const handleClearHistory = () => {
    if (window.confirm('Are you sure you want to clear your conversion history?')) {
      setHistory([]);
      showToast('Conversion history cleared.', 'success');
    }
  };

  const handleMarkdownChange = (newMarkdown) => {
    setResult((prev) => prev ? { ...prev, markdown: newMarkdown } : null);
    
    // Also update history item if it exists
    if (selectedFile?.fromHistory) {
      setHistory((prev) => 
        prev.map((item) => 
          item.filename === selectedFile.name 
            ? { ...item, markdown: newMarkdown } 
            : item
        )
      );
    }
  };

  const handleReset = () => {
    setSelectedFile(null);
    setResult(null);
  };

  return (
    <div className="app-container">
      {/* Left Sidebar - Branding & History */}
      <HistorySidebar 
        history={history}
        onSelectHistory={handleSelectHistory}
        onDeleteHistory={handleDeleteHistory}
        onClearHistory={handleClearHistory}
        activeId={history.find(h => h.filename === selectedFile?.name)?.id}
      />

      {/* Main Panel */}
      <main className="main-content">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '2rem' }}>
          <div>
            <h1 className="gradient-text" style={{ fontSize: '2rem', fontWeight: '800' }}>
              Convert Documents to Markdown
            </h1>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem', marginTop: '0.25rem' }}>
              Drag, convert, and inspect your files in a side-by-side layout.
            </p>
          </div>
          
          {selectedFile && (
            <button className="btn btn-primary" onClick={handleReset}>
              <Plus size={16} /> New Conversion
            </button>
          )}
        </div>

        <div className="panels-grid">
          {/* Left Sub-panel - Controls */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <DropZone 
              onFileSelect={handleFileSelect}
              selectedFile={selectedFile}
              isConverting={isConverting}
            />

            <SettingsPanel 
              settings={settings}
              onSettingsChange={setSettings}
            />

            {/* Quick Tips */}
            <div className="glass-panel" style={{ padding: '1.25rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
              <h4 style={{ color: 'var(--text-primary)', marginBottom: '0.5rem', fontWeight: '600' }}>Supported Converters:</h4>
              <ul style={{ paddingLeft: '1.25rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                <li>PDF documents & text extractors</li>
                <li>Word, PowerPoint, Excel tables & sheets</li>
                <li>HTML web-scrapes</li>
                <li>Images (OCR via AI) & Audio (transcriptions via AI)</li>
                <li>ZIP bundles containing media files</li>
              </ul>
            </div>
          </div>

          {/* Right Sub-panel - Display & Preview */}
          <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
            <PreviewPane 
              result={result}
              isConverting={isConverting}
              onClear={handleReset}
              onMarkdownChange={handleMarkdownChange}
            />
          </div>
        </div>
      </main>

      {/* Toast Notification Layer */}
      <div className="toast-container">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast toast-${toast.type}`}>
            <span style={{ fontSize: '0.9rem' }}>{toast.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
