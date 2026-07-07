# Workflow Ingestion and Presentation UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a production-grade user interface for the Document-to-Workflow Pipeline that supports file ingestion, shows an interactive loader, renders the workflow graph, and offers PPTX, PDF, and HTML downloads.

**Architecture:** Integrate the single-file React web application into the FastAPI server so it is served on `http://localhost:8000/`. The backend will enable CORS, serve index.html, and enrich the `/process` API JSON output to include the semantic knowledge data. The frontend will manage Upload, Processing, and View states dynamically.

**Tech Stack:** React 18, Vite, FastAPI, PyTest, Tailwind (standard inline CSS styles match current files).

## Global Constraints
- **CORS Enabled**: Backend must accept cross-origin requests for dev server debugging on port 5173.
- **Offline Mode**: If the index.html is loaded standalone (via script injection), it must bypass upload/processing.
- **Python Code Style**: Preserve all existing comments and docstrings.

---

### Task 1: Backend CORS, Static Serving, and API Enrichment

**Files:**
- Modify: `main.py`
- Modify: `tests/test_api.py`

**Interfaces:**
- Consumes: `pipeline/stage7_presentation.py` and output directories.
- Produces: `GET /` route serving `frontend/dist/index.html` (or fallback HTML).
- Produces: Enhanced `POST /process` returning `"knowledge"` key.

- [ ] **Step 1: Write the failing test in `tests/test_api.py`**
  Modify [tests/test_api.py](file:///C:/Users/hello/Desktop/DELL/tests/test_api.py) to check:
  - `GET /` returns 200 and custom setup page when no built index.html exists.
  - `POST /process` response includes the `knowledge` field in the JSON output.
  
  Add the following tests to `tests/test_api.py`:
  ```python
  def test_root_route_fallback():
      response = client.get("/")
      assert response.status_code == 200
      assert "Frontend Not Built" in response.text

  @patch("main.run_stage7")
  @patch("main.run_stage5")
  @patch("main.run_stage4")
  @patch("main.run_stage4_knowledge")
  @patch("main.run_stage3")
  @patch("main.run_stage2")
  @patch("main.run_stage1")
  def test_process_includes_knowledge(
      mock_run_stage1, mock_run_stage2, mock_run_stage3,
      mock_run_stage4_k, mock_run_stage4_g, mock_run_stage5, mock_run_stage7,
      tmp_path
  ):
      f1 = tmp_path / "raw_text.txt"
      f2 = tmp_path / "document.md"
      f3 = tmp_path / "workflow.json"
      f4 = tmp_path / "workflow_knowledge.json"
      f5 = tmp_path / "graph.json"
      f6 = tmp_path / "workflow.mmd"

      workflow_data = {"workflow_name": "Test Workflow", "steps": []}
      knowledge_data = {"workflow_name": "Test Workflow", "steps": [{"step_id": "S1", "title": "Start"}]}
      graph_data = {"nodes": [{"id": "S1", "label": "Start"}], "edges": []}

      with open(f3, "w") as f: json.dump(workflow_data, f)
      with open(f4, "w") as f: json.dump(knowledge_data, f)
      with open(f5, "w") as f: json.dump(graph_data, f)
      with open(f6, "w") as f: f.write("flowchart TD")

      mock_run_stage1.return_value = f1
      mock_run_stage2.return_value = f2
      mock_run_stage3.return_value = f3
      mock_run_stage4_k.return_value = f4
      mock_run_stage4_g.return_value = f5
      mock_run_stage5.return_value = f6
      mock_run_stage7.return_value = {"html": tmp_path / "w.html", "pdf": tmp_path / "w.pdf", "pptx": tmp_path / "w.pptx"}

      files = {"file": ("test.pdf", b"pdf data", "application/pdf")}
      response = client.post("/process", files=files)
      assert response.status_code == 200
      res = response.json()
      assert "knowledge" in res
      assert res["knowledge"]["steps"][0]["title"] == "Start"
  ```

- [ ] **Step 2: Run test to verify it fails**
  Run: `pytest tests/test_api.py -v`
  Expected: FAIL (routes `/` not found, `/process` doesn't return `knowledge`).

- [ ] **Step 3: Implement CORS, root route, and enrichment in `main.py`**
  Modify [main.py](file:///C:/Users/hello/Desktop/DELL/main.py):
  1. Add imports:
     ```python
     from fastapi.middleware.cors import CORSMiddleware
     from fastapi.responses import HTMLResponse, FileResponse
     ```
  2. Add middleware after creating `app`:
     ```python
     app.add_middleware(
         CORSMiddleware,
         allow_origins=["*"],
         allow_credentials=True,
         allow_methods=["*"],
         allow_headers=["*"],
     )
     ```
  3. Implement GET route at `/`:
     ```python
     @app.get("/", tags=["System"])
     async def read_root_index():
         dist_path = Path("frontend/dist/index.html")
         if dist_path.exists():
             return FileResponse(dist_path)
         return HTMLResponse(
             content="""
             <html>
                 <head><title>Setup Required</title></head>
                 <body style="background:#0f172a; color:#f1f5f9; font-family:sans-serif; text-align:center; padding-top:20vh;">
                     <h1>Frontend Not Built</h1>
                     <p>Please run <code>npm run build</code> inside the <code>frontend/</code> directory, then refresh this page.</p>
                 </body>
             </html>
             """,
             status_code=200
         )
     ```
  4. Enrich `POST /process` endpoint to load knowledge and return it:
     Find:
     ```python
         # Load final outputs
         try:
             with open(graph_json_path, "r", encoding="utf-8") as f:
                 graph_data = json.load(f)
         except Exception:
             graph_data = {}
     ```
     Add right below it:
     ```python
         try:
             with open(knowledge_json_path, "r", encoding="utf-8") as f:
                 knowledge_data = json.load(f)
         except Exception:
             knowledge_data = {}
     ```
     And return it in the response dictionary:
     ```python
         return {
             "workflow_name": workflow_data.get("workflow_name", "Extracted Workflow"),
             "workflow": workflow_data,
             "graph": graph_data,
             "knowledge": knowledge_data,
             "mermaid": mermaid_diagram,
             "status": "success",
             "outputs": output_urls
         }
     ```

- [ ] **Step 4: Run test to verify it passes**
  Run: `pytest tests/test_api.py -v`
  Expected: PASS

---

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

---

## 7. Verification Steps

1. Run backend tests to verify endpoints are valid:
   `pytest tests/test_api.py -v`
2. Build the React project to verify compilation succeeds and outputs single html:
   `cd frontend; npm run build; cd ..`
3. Run the backend locally:
   `python main.py`
4. Access `http://localhost:8000/` and complete a full document processing cycle.
