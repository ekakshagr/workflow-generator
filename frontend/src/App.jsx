import React, { useState, useEffect } from 'react';
import SearchBar from './SearchBar.jsx';
import WorkflowGraph from './WorkflowGraph.jsx';
import NodePanel from './NodePanel.jsx';

const UI_STATES = {
  UPLOAD: 'UPLOAD',
  PROCESSING: 'PROCESSING',
  VIEW: 'VIEW'
};

export default function App() {
  const [uiState, setUiState] = useState(UI_STATES.UPLOAD);
  const [data, setData] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedNode, setSelectedNode] = useState(null);
  const [loadingStage, setLoadingStage] = useState(0);
  const [errorMessage, setErrorMessage] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [downloadOpen, setDownloadOpen] = useState(false);

  // Dynamic loading stage prompts
  const loadingStages = [
    "Stage 1: Ingesting document & extracting text content...",
    "Stage 2: Structuring & normalizing text to Markdown...",
    "Stage 3: Parsing core logical workflow blocks using AI...",
    "Stage 4: Generating detailed semantic step knowledge...",
    "Stage 5: Generating visual graph coordinates...",
    "Stage 6: Rendering high-fidelity presentation files..."
  ];

  // Samples metadata for Quick-Try section
  const samples = [
    {
      name: "sample.pdf",
      label: "User Onboarding (PDF)",
      type: "PDF Document",
      size: "178 KB",
      icon: "📄",
      desc: "Standard selectable PDF detailing a typical user signup and registration workflow."
    },
    {
      name: "sample2.pdf",
      label: "Sales Pipeline (PDF)",
      type: "PDF Document",
      size: "182 KB",
      icon: "📈",
      desc: "Complex customer relationship management pipeline with conditional approval routes."
    },
    {
      name: "sampled.docx",
      label: "Corporate SOP (DOCX)",
      type: "Word Document",
      size: "22 KB",
      icon: "📝",
      desc: "Microsoft Word file outlining corporate procurement procedures and audit gates."
    },
    {
      name: "sampleim.jpg",
      label: "Scanned Process (JPG)",
      type: "Scanned OCR",
      size: "78 KB",
      icon: "🖼️",
      desc: "A scanned flow procedure image. Tests automatic OCR text extraction."
    }
  ];

  useEffect(() => {
    // Try to load pre-injected JSON if it is a standalone build file (Offline Mode)
    const scriptTag = document.getElementById('workflow-data');
    if (scriptTag) {
      try {
        const parsed = JSON.parse(scriptTag.textContent);
        // Ensure it is not the sample placeholder default
        if (
          parsed.graph &&
          parsed.graph.nodes &&
          parsed.graph.nodes.length > 0 &&
          parsed.knowledge?.workflow_name !== "Sample Process"
        ) {
          setData(parsed);
          setUiState(UI_STATES.VIEW);
          return;
        }
      } catch (err) {
        console.error('Failed to parse pre-injected workflow data:', err);
      }
    }
    setUiState(UI_STATES.UPLOAD);
  }, []);

  // Close dropdown when clicking outside
  useEffect(() => {
    if (!downloadOpen) return;
    const handleClose = () => setDownloadOpen(false);
    window.addEventListener('click', handleClose);
    return () => window.removeEventListener('click', handleClose);
  }, [downloadOpen]);

  // Animate the loading screen steps
  useEffect(() => {
    let interval;
    if (uiState === UI_STATES.PROCESSING) {
      setLoadingStage(0);
      interval = setInterval(() => {
        setLoadingStage(prev => (prev < loadingStages.length - 1 ? prev + 1 : prev));
      }, 2500);
    }
    return () => clearInterval(interval);
  }, [uiState]);

  const handleFileUpload = async (file) => {
    if (!file) return;
    
    // File validation: Size limit 50MB
    const maxSize = 50 * 1024 * 1024;
    if (file.size > maxSize) {
      setErrorMessage("File exceeds the 50MB size limit. Please upload a smaller document.");
      return;
    }

    // File validation: Type check
    const allowedExtensions = ['.pdf', '.docx', '.png', '.jpg', '.jpeg'];
    const extension = '.' + file.name.split('.').pop().toLowerCase();
    if (!allowedExtensions.includes(extension)) {
      setErrorMessage(`Unsupported file format. Please upload: ${allowedExtensions.join(', ')}`);
      return;
    }

    setErrorMessage(null);
    setUiState(UI_STATES.PROCESSING);

    const formData = new FormData();
    formData.append('file', file);

    const apiHost = window.location.port === '5173' ? 'http://localhost:8000' : '';

    try {
      const response = await fetch(`${apiHost}/process`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({ message: 'Unknown server error' }));
        throw new Error(errData.message || `Server returned status code ${response.status}`);
      }

      const resData = await response.json();
      setData({
        graph: resData.graph,
        knowledge: resData.knowledge,
        outputs: resData.outputs,
      });
      setUiState(UI_STATES.VIEW);
    } catch (err) {
      console.error(err);
      setErrorMessage(err.message || "An unexpected error occurred during processing.");
      setUiState(UI_STATES.UPLOAD);
    }
  };

  const handleTrySample = async (sampleName) => {
    setErrorMessage(null);
    setUiState(UI_STATES.PROCESSING);

    const apiHost = window.location.port === '5173' ? 'http://localhost:8000' : '';

    try {
      const response = await fetch(`${apiHost}/samples/${sampleName}`);
      if (!response.ok) {
        throw new Error(`Failed to fetch sample file: ${sampleName} (Status: ${response.status})`);
      }
      const blob = await response.blob();
      const file = new File([blob], sampleName, { type: blob.type || 'application/octet-stream' });
      await handleFileUpload(file);
    } catch (err) {
      console.error(err);
      setErrorMessage(err.message);
      setUiState(UI_STATES.UPLOAD);
    }
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFileUpload(e.target.files[0]);
    }
  };

  if (uiState === UI_STATES.UPLOAD) {
    return (
      <div style={{
        width: '100vw',
        height: '100vh',
        background: 'radial-gradient(circle at top left, rgba(59, 130, 246, 0.06), transparent 45%), radial-gradient(circle at bottom right, rgba(99, 102, 241, 0.05), transparent 45%), #090f19',
        color: '#f8fafc',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'flex-start',
        overflowY: 'auto',
        padding: '60px 20px',
        boxSizing: 'border-box',
        fontFamily: "'Plus Jakarta Sans', sans-serif"
      }}>
        <div style={{ width: '100%', maxWidth: '850px' }}>
          {/* Header/Title Block */}
          <div style={{ textAlign: 'center', marginBottom: '40px' }}>
            <div style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
              backgroundColor: 'rgba(59, 130, 246, 0.08)',
              border: '1px solid rgba(59, 130, 246, 0.15)',
              padding: '6px 14px',
              borderRadius: '20px',
              marginBottom: '16px',
              fontSize: '12px',
              fontWeight: '700',
              color: '#60a5fa',
              letterSpacing: '0.05em',
              textTransform: 'uppercase',
              boxShadow: '0 4px 10px rgba(59, 130, 246, 0.05)'
            }}>
              <span style={{ width: '6px', height: '6px', backgroundColor: '#3b82f6', borderRadius: '50%', display: 'inline-block' }}></span>
              Document-to-Workflow Engine
            </div>
            <h1 style={{
              fontSize: '38px',
              fontWeight: '800',
              margin: '0 0 12px 0',
              color: '#ffffff',
              fontFamily: "'Outfit', sans-serif",
              letterSpacing: '-0.02em',
              background: 'linear-gradient(135deg, #ffffff, #94a3b8)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent'
            }}>
              Automate Ingestion & Mapping
            </h1>
            <p style={{ color: '#94a3b8', fontSize: '15px', maxWidth: '580px', margin: '0 auto', lineHeight: '1.6' }}>
              Convert procedures, standard operating guidelines (SOPs), text policies, or scanned workflows into clean, interactive diagrams and visual presentations.
            </p>
          </div>

          {/* Error Alert Box */}
          {errorMessage && (
            <div style={{
              backgroundColor: 'rgba(127, 29, 29, 0.4)',
              border: '1px solid rgba(239, 68, 68, 0.25)',
              padding: '14px 18px',
              borderRadius: '12px',
              marginBottom: '28px',
              color: '#fca5a5',
              fontSize: '13.5px',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '10px',
              boxShadow: '0 10px 15px -3px rgba(0,0,0,0.2)'
            }}>
              <span style={{ fontSize: '16px', lineHeight: '1' }}>⚠️</span>
              <div style={{ flex: 1 }}>
                <strong style={{ color: '#ef4444' }}>Pipeline Error: </strong> {errorMessage}
              </div>
            </div>
          )}

          {/* Drag & Drop Main Card */}
          <div
            onDragEnter={handleDrag}
            onDragOver={handleDrag}
            onDragLeave={handleDrag}
            onDrop={handleDrop}
            style={{
              border: `2px dashed ${dragActive ? '#3b82f6' : '#1e293b'}`,
              backgroundColor: dragActive ? 'rgba(59, 130, 246, 0.05)' : 'rgba(15, 23, 42, 0.65)',
              backdropFilter: 'blur(12px)',
              padding: '50px 30px',
              borderRadius: '16px',
              textAlign: 'center',
              cursor: 'pointer',
              transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
              boxShadow: dragActive ? '0 0 30px rgba(59, 130, 246, 0.15), inset 0 2px 4px rgba(0,0,0,0.1)' : '0 20px 25px -5px rgba(0,0,0,0.3)',
              marginBottom: '40px',
              position: 'relative',
              overflow: 'hidden',
            }}
            onClick={() => document.getElementById('file-upload-input').click()}
            onMouseEnter={(e) => {
              if (!dragActive) {
                e.currentTarget.style.borderColor = '#334155';
                e.currentTarget.style.boxShadow = '0 20px 25px -5px rgba(0,0,0,0.4), 0 0 20px rgba(59, 130, 246, 0.03)';
              }
            }}
            onMouseLeave={(e) => {
              if (!dragActive) {
                e.currentTarget.style.borderColor = '#1e293b';
                e.currentTarget.style.boxShadow = '0 20px 25px -5px rgba(0,0,0,0.3)';
              }
            }}
          >
            <input
              id="file-upload-input"
              type="file"
              style={{ display: 'none' }}
              accept=".pdf,.docx,.png,.jpg,.jpeg"
              onChange={handleFileChange}
            />
            
            <div style={{
              width: '64px',
              height: '64px',
              borderRadius: '50%',
              backgroundColor: '#0b0f19',
              border: '1px solid #1e293b',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginBottom: '20px',
              fontSize: '24px',
              boxShadow: '0 8px 16px rgba(0,0,0,0.2)'
            }}>
              📥
            </div>
            
            <h3 style={{ fontSize: '20px', fontWeight: '700', margin: '0 0 8px 0', color: '#f8fafc', fontFamily: "'Outfit', sans-serif" }}>
              Drag & Drop files here
            </h3>
            <p style={{ fontSize: '13.5px', color: '#64748b', margin: '0 0 24px 0', lineHeight: '1.5' }}>
              Or click to browse from your device. Supports <strong style={{ color: '#94a3b8' }}>PDF, DOCX, PNG, JPG, JPEG</strong>.<br />
              <span style={{ fontSize: '11px', color: '#475569' }}>Max file size: 50MB</span>
            </p>
            
            <button style={{
              backgroundColor: '#3b82f6',
              color: '#ffffff',
              border: 'none',
              padding: '12px 28px',
              borderRadius: '8px',
              fontWeight: '700',
              cursor: 'pointer',
              fontSize: '13.5px',
              boxShadow: '0 4px 14px rgba(59, 130, 246, 0.3)',
              transition: 'all 0.2s',
              fontFamily: "'Outfit', sans-serif",
            }}>
              Browse Files
            </button>
          </div>


        </div>
      </div>
    );
  }

  if (uiState === UI_STATES.PROCESSING) {
    return (
      <div style={{
        width: '100vw',
        height: '100vh',
        background: 'radial-gradient(circle at center, rgba(59, 130, 246, 0.05), transparent 60%), #090f19',
        color: '#f8fafc',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '24px',
        boxSizing: 'border-box',
        fontFamily: "'Plus Jakarta Sans', sans-serif"
      }}>
        <div style={{ textAlign: 'center', width: '100%', maxWidth: '520px' }}>
          {/* Glowing Spinner */}
          <div style={{ position: 'relative', width: '80px', height: '80px', margin: '0 auto 28px auto' }}>
            <div style={{
              width: '80px',
              height: '80px',
              border: '4px solid #1e293b',
              borderTop: '4px solid #3b82f6',
              borderRadius: '50%',
              animation: 'spin 1.2s cubic-bezier(0.5, 0, 0.5, 1) infinite',
              boxShadow: '0 0 20px rgba(59, 130, 246, 0.3)'
            }} />
            <div style={{
              position: 'absolute',
              top: '10px',
              left: '10px',
              width: '60px',
              height: '60px',
              border: '4px solid transparent',
              borderBottom: '4px solid #818cf8',
              borderRadius: '50%',
              animation: 'spin-reverse 1.2s linear infinite',
            }} />
          </div>
          <style>{`
            @keyframes spin {
              0% { transform: rotate(0deg); }
              100% { transform: rotate(360deg); }
            }
            @keyframes spin-reverse {
              0% { transform: rotate(360deg); }
              100% { transform: rotate(0deg); }
            }
            @keyframes pulse-slow {
              0%, 100% { opacity: 0.6; }
              50% { opacity: 1; }
            }
          `}</style>
          
          <h2 style={{ fontSize: '24px', fontWeight: '800', margin: '0 0 10px 0', fontFamily: "'Outfit', sans-serif" }}>
            Processing Pipeline Active
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '14.5px', marginBottom: '32px', lineHeight: '1.6' }}>
            Extracting document layout structures, analyzing transition routes, building representations, and compiling presentations.
          </p>

          {/* Terminal log steps */}
          <div style={{
            textAlign: 'left',
            backgroundColor: 'rgba(15, 23, 42, 0.85)',
            border: '1px solid #1e293b',
            padding: '20px',
            borderRadius: '16px',
            boxShadow: '0 15px 30px rgba(0,0,0,0.4)',
            backdropFilter: 'blur(8px)',
          }}>
            {loadingStages.map((stage, idx) => {
              const isCompleted = idx < loadingStage;
              const isActive = idx === loadingStage;
              
              let iconColor = "#475569";
              let textColor = "#475569";
              let fontWeight = "500";
              let icon = (
                <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style={{ marginTop: '3px' }}>
                  <circle cx="6" cy="6" r="4.5" stroke="#334155" strokeWidth="1.5" />
                </svg>
              );

              if (isCompleted) {
                iconColor = "#10b981";
                textColor = "#a7f3d0";
                icon = (
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#10b981" strokeWidth="3" style={{ marginTop: '2px' }}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                );
              } else if (isActive) {
                iconColor = "#3b82f6";
                textColor = "#f8fafc";
                fontWeight = "700";
                icon = (
                  <div style={{
                    width: '8px',
                    height: '8px',
                    backgroundColor: '#3b82f6',
                    borderRadius: '50%',
                    marginTop: '5px',
                    boxShadow: '0 0 8px #3b82f6',
                    animation: 'pulse-slow 1s infinite'
                  }} />
                );
              }

              return (
                <div key={idx} style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '12px',
                  fontSize: '13px',
                  margin: '12px 0',
                  color: textColor,
                  fontWeight: fontWeight,
                  transition: 'color 0.3s',
                }}>
                  <span style={{ display: 'flex', alignItems: 'center', width: '16px', justifyContent: 'center', flexShrink: 0 }}>
                    {icon}
                  </span>
                  <span>{stage}</span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    );
  }

  const { graph, knowledge, outputs } = data;
  const workflowName = knowledge?.workflow_name || 'Workflow Diagram';
  const generatedAt = knowledge?.generated_at 
    ? new Date(knowledge.generated_at).toLocaleString('en-US', { timeZone: 'Asia/Kolkata' }) + ' IST'
    : 'Unknown date';

  // Retrieve absolute URLs for outputs
  const apiHost = window.location.port === '5173' ? 'http://localhost:8000' : '';
  const pptxUrl = outputs?.pptx ? `${apiHost}${outputs.pptx}` : null;
  const pdfUrl = outputs?.pdf ? `${apiHost}${outputs.pdf}` : null;
  const htmlUrl = outputs?.html ? `${apiHost}${outputs.html}` : null;

  return (
    <div style={{
      width: '100vw',
      height: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#0b0f19',
      color: '#f1f5f9',
      fontFamily: "'Plus Jakarta Sans', sans-serif"
    }}>
      {/* Top Navigation / Dashboard Bar */}
      <header style={{
        height: '76px',
        backgroundColor: '#0f172a',
        borderBottom: '1px solid #1e293b',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: '0 24px',
        position: 'relative',
        flexShrink: 0,
        boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)',
        zIndex: 10,
      }}>
        {/* Left Side Title & Meta */}
        <div style={{ display: 'flex', flexDirection: 'column', minWidth: 0, maxWidth: '30%' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <h1 style={{
              margin: 0,
              fontSize: '16px',
              fontWeight: '800',
              color: '#ffffff',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
              fontFamily: "'Outfit', sans-serif",
            }} title={workflowName}>
              {workflowName}
            </h1>
            <span style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '9px',
              fontWeight: '800',
              backgroundColor: 'rgba(16, 185, 129, 0.1)',
              color: '#10b981',
              padding: '2px 6px',
              borderRadius: '4px',
              border: '1px solid rgba(16, 185, 129, 0.15)',
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              flexShrink: 0
            }}>
              <span style={{ width: '4px', height: '4px', backgroundColor: '#10b981', borderRadius: '50%' }}></span>
              Loaded
            </span>
          </div>
          <span style={{ fontSize: '10.5px', color: '#64748b', marginTop: '3px' }}>
            Generated: {generatedAt}
          </span>
        </div>

        {/* Center Search Bar */}
        <SearchBar searchQuery={searchQuery} setSearchQuery={setSearchQuery} />

        {/* Right Side Control Panel */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          
          {/* Custom Dropdown for Downloads */}
          <div style={{ position: 'relative' }}>
            <button
              onClick={(e) => {
                e.stopPropagation();
                setDownloadOpen(!downloadOpen);
              }}
              style={{
                background: 'linear-gradient(135deg, #3b82f6, #1d4ed8)',
                color: '#ffffff',
                border: 'none',
                padding: '10px 18px',
                borderRadius: '8px',
                fontWeight: '700',
                cursor: 'pointer',
                fontSize: '13px',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                boxShadow: '0 4px 14px rgba(59, 130, 246, 0.35)',
                transition: 'all 0.2s',
                fontFamily: "'Outfit', sans-serif",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-1px)';
                e.currentTarget.style.boxShadow = '0 6px 18px rgba(59, 130, 246, 0.45)';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.boxShadow = '0 4px 14px rgba(59, 130, 246, 0.35)';
              }}
            >
              <span>📥 Export Presentation</span>
              <span style={{
                fontSize: '8px',
                transform: downloadOpen ? 'rotate(180deg)' : 'rotate(0deg)',
                transition: 'transform 0.2s'
              }}>▼</span>
            </button>
            
            {downloadOpen && (
              <div
                onClick={(e) => e.stopPropagation()}
                style={{
                  position: 'absolute',
                  top: '46px',
                  right: 0,
                  backgroundColor: '#0f172a',
                  border: '1px solid #1e293b',
                  borderRadius: '12px',
                  width: '290px',
                  boxShadow: '0 10px 30px rgba(0,0,0,0.5)',
                  zIndex: 100,
                  padding: '8px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '4px',
                }}
              >
                {pptxUrl && (
                  <a
                    href={pptxUrl}
                    target="_blank"
                    rel="noreferrer"
                    onClick={() => setDownloadOpen(false)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '12px',
                      padding: '10px 12px',
                      borderRadius: '8px',
                      color: '#cbd5e1',
                      textDecoration: 'none',
                      fontSize: '12.5px',
                      fontWeight: '700',
                      transition: 'all 0.2s',
                      textAlign: 'left'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.backgroundColor = '#1e293b';
                      e.currentTarget.style.color = '#ffffff';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.backgroundColor = 'transparent';
                      e.currentTarget.style.color = '#cbd5e1';
                    }}
                  >
                    <span style={{ fontSize: '20px', padding: '6px', backgroundColor: 'rgba(249, 115, 22, 0.1)', borderRadius: '6px', display: 'inline-flex' }}>📊</span>
                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                      <span style={{ color: '#f8fafc' }}>PowerPoint Slide Deck</span>
                      <span style={{ fontSize: '10px', color: '#64748b', fontWeight: 'normal', marginTop: '2px' }}>Editable slides & shapes (.pptx)</span>
                    </div>
                  </a>
                )}
                
                {pdfUrl && (
                  <a
                    href={pdfUrl}
                    target="_blank"
                    rel="noreferrer"
                    onClick={() => setDownloadOpen(false)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '12px',
                      padding: '10px 12px',
                      borderRadius: '8px',
                      color: '#cbd5e1',
                      textDecoration: 'none',
                      fontSize: '12.5px',
                      fontWeight: '700',
                      transition: 'all 0.2s',
                      textAlign: 'left'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.backgroundColor = '#1e293b';
                      e.currentTarget.style.color = '#ffffff';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.backgroundColor = 'transparent';
                      e.currentTarget.style.color = '#cbd5e1';
                    }}
                  >
                    <span style={{ fontSize: '20px', padding: '6px', backgroundColor: 'rgba(239, 68, 68, 0.1)', borderRadius: '6px', display: 'inline-flex' }}>📄</span>
                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                      <span style={{ color: '#f8fafc' }}>Vector PDF Report</span>
                      <span style={{ fontSize: '10px', color: '#64748b', fontWeight: 'normal', marginTop: '2px' }}>Searchable vector document (.pdf)</span>
                    </div>
                  </a>
                )}
                
                {htmlUrl && (
                  <a
                    href={htmlUrl}
                    target="_blank"
                    rel="noreferrer"
                    onClick={() => setDownloadOpen(false)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '12px',
                      padding: '10px 12px',
                      borderRadius: '8px',
                      color: '#cbd5e1',
                      textDecoration: 'none',
                      fontSize: '12.5px',
                      fontWeight: '700',
                      transition: 'all 0.2s',
                      textAlign: 'left'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.backgroundColor = '#1e293b';
                      e.currentTarget.style.color = '#ffffff';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.backgroundColor = 'transparent';
                      e.currentTarget.style.color = '#cbd5e1';
                    }}
                  >
                    <span style={{ fontSize: '20px', padding: '6px', backgroundColor: 'rgba(59, 130, 246, 0.1)', borderRadius: '6px', display: 'inline-flex' }}>🌐</span>
                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                      <span style={{ color: '#f8fafc' }}>Interactive HTML Page</span>
                      <span style={{ fontSize: '10px', color: '#64748b', fontWeight: 'normal', marginTop: '2px' }}>Self-contained offline viewer (.html)</span>
                    </div>
                  </a>
                )}
              </div>
            )}
          </div>

          {/* Restart/Upload Button */}
          <button
            onClick={() => {
              setSearchQuery('');
              setSelectedNode(null);
              setUiState(UI_STATES.UPLOAD);
            }}
            style={{
              backgroundColor: 'transparent',
              color: '#94a3b8',
              border: '1px solid #1e293b',
              padding: '9px 16px',
              borderRadius: '8px',
              fontWeight: '700',
              cursor: 'pointer',
              fontSize: '13px',
              transition: 'all 0.2s',
              fontFamily: "'Outfit', sans-serif",
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.backgroundColor = '#1e293b';
              e.currentTarget.style.color = '#f8fafc';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.backgroundColor = 'transparent';
              e.currentTarget.style.color = '#94a3b8';
            }}
          >
            🔄 New Ingestion
          </button>
        </div>
      </header>

      {/* Main Content Workspace */}
      <div style={{
        flex: 1,
        display: 'flex',
        position: 'relative',
        overflow: 'hidden',
      }}>
        {/* Left side Graph Area */}
        <div style={{ flex: 1, height: '100%', backgroundColor: '#090f19' }}>
          <WorkflowGraph
            graph={graph}
            knowledge={knowledge}
            searchQuery={searchQuery}
            selectedNode={selectedNode}
            onNodeClick={(node) => setSelectedNode(node)}
          />
        </div>

        {/* Right side Detail Drawer Panel */}
        <NodePanel
          selectedNode={selectedNode}
          knowledge={knowledge}
          onClose={() => setSelectedNode(null)}
        />
      </div>
    </div>
  );
}
