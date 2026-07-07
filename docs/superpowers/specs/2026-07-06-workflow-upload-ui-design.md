# Design Spec: Workflow Document Upload & Presentation Download User Interface

This document specifies the design and implementation plan for integrating a file upload dashboard and downloadable presentation outputs (.pptx, .pdf, .html) into the Document-to-Workflow Pipeline web interface.

## 1. Objectives

- **Direct Ingestion UI**: Provide a visual, drag-and-drop landing page allowing users to upload documents (PDF, DOCX) or images directly into the browser.
- **Pipeline Stage Loading**: Show an engaging, stage-by-stage progress loader detailing text extraction, AI workflow parsing, graph layout, and presentation rendering.
- **Interactive Graph Integration**: Once processed, automatically render the interactive React Flow workflow diagram on screen.
- **Multi-Format Export/Download**: Provide clean buttons/options to download generated presentation exports (PowerPoint slide decks, ReportLab PDFs, and self-contained interactive HTML).
- **Zero-Config Runner Experience**: Let users access this UI by running the FastAPI server and opening `http://localhost:8000/`.
- **Offline Compatibility**: Ensure downloaded HTML files are self-contained and run fully offline without requiring a running backend.

---

## 2. Architecture & Data Flow

### Complete System Workflow

```mermaid
graph TD
    User([User in Browser]) -->|Loads http://localhost:8000/| GET_Root[GET /]
    GET_Root -->|Serves index.html| Frontend[React App: Upload State]
    User -->|Uploads File| DragDrop[Drag & Drop / File Selector]
    DragDrop -->|POST /process with multipart form file| API_Process[FastAPI /process]
    
    subgraph Backend Pipeline Stages
        API_Process --> S1[Stage 1: Text Extraction]
        S1 --> S2[Stage 2: Markdown Normalization]
        S2 --> S3[Stage 3: Workflow Extraction]
        S3 --> S4[Stage 4: Knowledge Gen]
        S4 --> S5[Stage 5: Graph Generation]
        S5 --> S6[Stage 6: Mermaid Diagram]
        S6 --> S7[Stage 7: Presentation Layers]
    end
    
    S7 -->|Produces PPTX, PDF, HTML| OutputDir[(Outputs Directory)]
    OutputDir -->|workflow_knowledge.json| ReturnProcess[Return JSON response]
    ReturnProcess -->|Returns Graph + Knowledge + File Paths| Frontend
    
    Frontend -->|Transitions to View State| FlowCanvas[React Flow Workspace]
    User -->|Clicks Download PPTX/PDF/HTML| GET_Outputs[GET /outputs/{filename}]
    GET_Outputs -->|Streams file to browser| User
```

---

## 3. Backend Implementation Details

We will modify [main.py](file:///C:/Users/hello/Desktop/DELL/main.py) to enable CORS, serve the built React bundle, and enrich the `/process` API return payload.

### 3.1 CORS Configuration
To allow local Vite dev server development on port `5173` to hit the API server on port `8000`, we will add FastAPI `CORSMiddleware`.
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 3.2 Serving Built Frontend
We will add a GET route at `/` that serves the built index.html from `frontend/dist/index.html`.
* If the file is missing, it will serve a visually pleasing warning page instructing the developer to run `npm run build` inside the `frontend` directory.
```python
from fastapi.responses import HTMLResponse, FileResponse

@app.get("/", tags=["System"])
async def read_index():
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

### 3.3 Enhanced `/process` Endpoint
We will modify `/process` to read and load `outputs/workflow_knowledge.json` (Stage 4 output) and return it in the payload.
```python
        # Stage 4: Knowledge
        try:
            knowledge_json_path = run_stage4_knowledge(workflow_json_path, doc_md_path)
        except Exception as e:
            logger.warning(f"Knowledge generation failed/skipped in process: {e}")
            knowledge_json_path = config.OUTPUT_DIR / "workflow_knowledge.json"
            ...

        # Load knowledge data for frontend
        try:
            with open(knowledge_json_path, "r", encoding="utf-8") as f:
                knowledge_data = json.load(f)
        except Exception:
            knowledge_data = {}
```
This data will be returned under the `knowledge` key in the response:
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

---

## 4. Frontend Implementation Details

We will update [App.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/App.jsx) to control application state and interface with the backend.

### 4.1 Interface States
```javascript
const UI_STATES = {
  UPLOAD: 'UPLOAD',
  PROCESSING: 'PROCESSING',
  VIEW: 'VIEW'
};
```

### 4.2 Data Fetching & Upload Flow
When the user selects a file:
1. State changes to `PROCESSING`.
2. A `FormData` object containing the file is sent via `fetch` to `/process`.
3. We set simulated progress updates in milliseconds matching expected execution benchmarks.
4. On success:
   - Extract `graph` and `knowledge` from the JSON response.
   - Extract `outputs` containing the HTML, PDF, and PPTX URLs.
   - Transition state to `VIEW`.
5. On error:
   - Display a clean error alert with details and support for recovery.

### 4.3 Upload Page Design
- A centered card with an upload icon.
- Interactive drag & drop handlers (`onDragOver`, `onDragLeave`, `onDrop`).
- File validation (displaying errors if file size is >50MB or if the file type is unsupported).

### 4.4 Loading screen Checklist
During `PROCESSING`, a simulated progress check is displayed with checks lighting up progressively:
- `Stage 1: Extracting text from document...` (0 - 2s)
- `Stage 2: Normalizing headings & layout...` (2s - 4s)
- `Stage 3: Parsing core workflow structure (AI model)...` (4s - 8s)
- `Stage 4: Generating detailed step definitions...` (8s - 12s)
- `Stage 5: Rendering process flow & presentations...` (12s - completion)

### 4.5 Header and Downloads Control
In the `VIEW` state, the top navigation header will offer:
- **Download PPTX** -> points to the generated python-pptx presentation.
- **Download PDF** -> points to the generated ReportLab vector report.
- **Download HTML** -> points to the standalone, self-contained interactive viewer.
- **Start New** -> resets data state to `UPLOAD` so users can ingest a new document.

---

## 5. Offline Compatibility Safeguard

To ensure offline HTML downloads work correctly, the frontend initialization will check:
```javascript
useEffect(() => {
  const scriptTag = document.getElementById('workflow-data');
  if (scriptTag) {
    try {
      const parsed = JSON.parse(scriptTag.textContent);
      // Ensure it is not the sample placeholder default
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
```
If no script tag exists or contains empty/sample data, the app defaults to the `UPLOAD` page. If a populated script tag is present, it directly displays the graph.

---

## 6. Verification and Testing Plan

- **Manual Testing**:
  1. Build the React project using `npm run build`.
  2. Run the backend server using `python main.py`.
  3. Navigate to `http://localhost:8000/`. Verify the upload form displays.
  4. Upload `sample.pdf` and check the loading screen stages.
  5. Confirm graph renders, and search highlights work.
  6. Click "Download PPTX/PDF/HTML" and confirm files download and open correctly.
- **Offline Ingestion Test**:
  1. Open the downloaded `workflow.html` directly from local storage.
  2. Verify that it displays the interactive graph directly without showing the upload prompt or breaking.
