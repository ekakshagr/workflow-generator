### Task 2: Frontend Upload, Ingestion, and Download Interface

**Files:**
- Modify: `frontend/src/App.jsx`

**Interfaces:**
- Consumes: `/process` API endpoint via POST upload.
- Produces: Dynamic layout handling `UPLOAD`, `PROCESSING`, and `VIEW` states.

- [ ] **Step 1: Replace implementation of `App.jsx`**
  Modify [App.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/App.jsx) to implement the upload panel, loader panel, reset controls, and downloads dropdown.

  ```javascript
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

    // Dynamic loading stage prompts
    const loadingStages = [
      "Stage 1: Extracting raw text from document...",
      "Stage 2: Structuring and normalizing markdown text...",
      "Stage 3: Parsing core workflows using AI model...",
      "Stage 4: Generating detailed semantic step knowledge...",
      "Stage 5: Rendering process coordinates and graphs...",
      "Stage 6: Rendering high-fidelity presentation files..."
    ];

    useEffect(() => {
      // Try to load pre-injected JSON if it is a standalone build file (Offline Mode)
      const scriptTag = document.getElementById('workflow-data');
      if (scriptTag) {
        try {
          const parsed = JSON.parse(scriptTag.textContent);
          if (parsed.graph && parsed.graph.nodes && parsed.graph.nodes.length > 0) {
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

    // Animate the loading screen steps
    useEffect(() => {
      let interval;
      if (uiState === UI_STATES.PROCESSING) {
        setLoadingStage(0);
        interval = setInterval(() => {
          setLoadingStage(prev => (prev < loadingStages.length - 1 ? prev + 1 : prev));
        }, 3000);
      }
      return () => clearInterval(interval);
    }, [uiState]);

    const handleFileUpload = async (file) => {
      if (!file) return;
      setErrorMessage(null);
      setUiState(UI_STATES.PROCESSING);

      const formData = new FormData();
      formData.append('file', file);

      // Determine API Host: use window.location if served from backend, else localhost:8000
      const apiHost = window.location.port === '5173' ? 'http://localhost:8000' : '';

      try {
        const response = await fetch(`${apiHost}/process`, {
          method: 'POST',
          body: formData,
        });

        if (!response.ok) {
          const errData = await response.json().catch(() => ({ message: 'Unknown server error' }));
          throw new Error(errData.message || `Server returned ${response.status}`);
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
          backgroundColor: '#0f172a',
          color: '#f8fafc',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          fontFamily: 'Inter, system-ui, sans-serif'
        }}>
          <div style={{ width: '100%', maxWidth: '550px', padding: '24px' }}>
            <div style={{ textAlign: 'center', marginBottom: '32px' }}>
              <h1 style={{ fontSize: '32px', fontWeight: 'bold', margin: '0 0 10px 0', color: '#f8fafc' }}>
                Workflow Document Ingestion
              </h1>
              <p style={{ color: '#94a3b8', fontSize: '15px', margin: 0 }}>
                Convert your procedure documents, SOPs, or images into fully interactive workflow diagrams.
              </p>
            </div>

            {errorMessage && (
              <div style={{
                backgroundColor: '#7f1d1d',
                border: '1px solid #f87171',
                padding: '12px 16px',
                borderRadius: '8px',
                marginBottom: '20px',
                color: '#fca5a5',
                fontSize: '14px'
              }}>
                <strong>Error: </strong> {errorMessage}
              </div>
            )}

            <div
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
              style={{
                border: `2px dashed ${dragActive ? '#3b82f6' : '#334155'}`,
                backgroundColor: dragActive ? '#1e293b' : '#111827',
                padding: '40px 24px',
                borderRadius: '12px',
                textAlign: 'center',
                cursor: 'pointer',
                transition: 'all 0.2s ease-in-out',
                boxShadow: dragActive ? '0 0 20px rgba(59, 130, 246, 0.2)' : 'none'
              }}
              onClick={() => document.getElementById('file-upload-input').click()}
            >
              <input
                id="file-upload-input"
                type="file"
                style={{ display: 'none' }}
                accept=".pdf,.docx,.png,.jpg,.jpeg"
                onChange={handleFileChange}
              />
              
              <div style={{ fontSize: '48px', marginBottom: '16px', color: dragActive ? '#3b82f6' : '#64748b' }}>
                📂
              </div>
              <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: '0 0 8px 0', color: '#f1f5f9' }}>
                Drag & Drop Document / Image
              </h3>
              <p style={{ fontSize: '13px', color: '#64748b', margin: '0 0 16px 0' }}>
                Supports PDF, DOCX, PNG, JPG, JPEG
              </p>
              <button style={{
                backgroundColor: '#3b82f6',
                color: '#ffffff',
                border: 'none',
                padding: '10px 20px',
                borderRadius: '6px',
                fontWeight: 'bold',
                cursor: 'pointer',
                fontSize: '14px'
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
          backgroundColor: '#0f172a',
          color: '#f8fafc',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          fontFamily: 'Inter, system-ui, sans-serif'
        }}>
          <div style={{ textAlign: 'center', maxWidth: '480px', padding: '24px' }}>
            <div style={{
              width: '60px',
              height: '60px',
              border: '4px solid #334155',
              borderTop: '4px solid #3b82f6',
              borderRadius: '50%',
              margin: '0 auto 24px auto',
              animation: 'spin 1s linear infinite',
              boxShadow: '0 0 15px rgba(59, 130, 246, 0.4)'
            }} />
            <style>{`
              @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
              }
            `}</style>
            
            <h2 style={{ fontSize: '22px', fontWeight: 'bold', margin: '0 0 16px 0' }}>
              Processing Document
            </h2>
            <p style={{ color: '#94a3b8', fontSize: '14px', marginBottom: '32px', lineHeight: '1.6' }}>
              Please wait while our pipeline extracts the content, parses the step logic, and generates visual presentation files.
            </p>

            <div style={{ textAlign: 'left', backgroundColor: '#111827', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              {loadingStages.map((stage, idx) => {
                let statusIcon = "⚪";
                let color = "#64748b";
                if (idx < loadingStage) {
                  statusIcon = "✅";
                  color = "#10b981";
                } else if (idx === loadingStage) {
                  statusIcon = "⚡";
                  color = "#3b82f6";
                }
                return (
                  <div key={idx} style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    fontSize: '13px',
                    margin: '8px 0',
                    color: color,
                    fontWeight: idx === loadingStage ? 'bold' : 'normal'
                  }}>
                    <span>{statusIcon}</span>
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
      ? new Date(knowledge.generated_at).toLocaleString() 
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
        backgroundColor: '#0f172a',
        color: '#f1f5f9',
        fontFamily: 'Inter, system-ui, sans-serif'
      }}>
        {/* Top Navigation / Dashboard Bar */}
        <header style={{
          height: '70px',
          backgroundColor: '#1e293b',
          borderBottom: '1px solid #334155',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '0 24px',
          position: 'relative',
          flexShrink: 0,
        }}>
          {/* Left Side Title & Meta */}
          <div>
            <h1 style={{ margin: 0, fontSize: '18px', fontWeight: 'bold', color: '#f8fafc' }}>
              {workflowName}
            </h1>
            <span style={{ fontSize: '11px', color: '#64748b' }}>
              Generated at: {generatedAt}
            </span>
          </div>

          {/* Center Search Bar */}
          <SearchBar searchQuery={searchQuery} setSearchQuery={setSearchQuery} />

          {/* Right Side Control Panel */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            {/* Download Presentation Panel */}
            <div style={{ position: 'relative', display: 'inline-block' }}>
              <select
                onChange={(e) => {
                  if (e.target.value) {
                    window.open(e.target.value, '_blank');
                    e.target.value = ''; // reset selection
                  }
                }}
                style={{
                  backgroundColor: '#3b82f6',
                  color: '#ffffff',
                  border: 'none',
                  padding: '8px 14px',
                  borderRadius: '6px',
                  fontWeight: 'bold',
                  cursor: 'pointer',
                  fontSize: '13px',
                  outline: 'none'
                }}
              >
                <option value="">📥 Download Presentation</option>
                {pptxUrl && <option value={pptxUrl}>PowerPoint Slide Deck (.pptx)</option>}
                {pdfUrl && <option value={pdfUrl}>Vector PDF Report (.pdf)</option>}
                {htmlUrl && <option value={htmlUrl}>Interactive HTML Page (.html)</option>}
              </select>
            </div>

            {/* Restart/Upload Button */}
            <button
              onClick={() => setUiState(UI_STATES.UPLOAD)}
              style={{
                backgroundColor: '#0f172a',
                color: '#94a3b8',
                border: '1px solid #334155',
                padding: '8px 14px',
                borderRadius: '6px',
                fontWeight: 'bold',
                cursor: 'pointer',
                fontSize: '13px'
              }}
            >
              🔄 Upload New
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
          <div style={{ flex: 1, height: '100%' }}>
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
  ```
