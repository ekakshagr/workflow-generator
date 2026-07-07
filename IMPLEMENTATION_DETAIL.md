# Document-to-Workflow Pipeline: Complete Developer & AI Implementation Guide

This document is a comprehensive, production-grade guide detailing the implementation, architecture, and tech stack of the **Document-to-Workflow Pipeline** project. It is structured to provide an incoming developer or AI model with the complete context required to understand, run, maintain, and extend the system.

---

## 1. System Architecture & Logical Data Flow

The Document-to-Workflow Pipeline is a modular, multi-stage processing system that ingests unstructured documents (PDFs, DOCX, images) and converts them into structured workflows, interactive visualizations, and high-fidelity presentations.

### Pipeline Stages Diagram

```mermaid
graph TD
    Input[Input File: PDF, DOCX, Image] --> S1[Stage 1: Extraction]
    S1 -->|raw_text.txt| S2[Stage 2: Normalization]
    S2 -->|document.md| S3[Stage 3: Workflow Extraction]
    S3 -->|workflow.json| S4[Stage 4: Knowledge Generation]
    S3 -->|workflow.json| S5[Stage 5: Graph Generation]
    S4 -->|workflow_knowledge.json| S7[Stage 7: Presentation Layer]
    S5 -->|graph.json| S6[Stage 6: Mermaid Flowchart]
    S5 -->|graph.json| S7
    S6 -->|workflow.mmd| S7
    S7 -->|Outputs| HTML[workflow.html: React Flow Canvas]
    S7 -->|Outputs| PDF[workflow.pdf: ReportLab Vector PDF]
    S7 -->|Outputs| PPTX[workflow.pptx: Editable PowerPoint]
```

### Stage Interdependency Details

* **[stage1_extraction.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage1_extraction.py)** extracts raw text directly or via OCR.
* **[stage2_markdown.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage2_markdown.py)** takes raw text and yields clean Markdown.
* **[stage3_workflow.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage3_workflow.py)** queries an LLM to parse structured logical steps.
* **[stage4_knowledge.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage4_knowledge.py)** uses the Markdown context and extracted workflow to generate deep semantic metadata.
* **[stage5_graph.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage5_graph.py)** builds a logical graph from the workflow steps.
* **[stage6_mermaid.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage6_mermaid.py)** translates the graph into a Mermaid.js diagram definition.
* **[stage7_presentation.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage7_presentation.py)** uses the logical graph, layout coordinates, and semantic knowledge to render final deliverables (HTML, PDF, PowerPoint).

---

## 2. Directory Structure & File Map

The workspace is organized to isolate data contracts, stage logic, presentation generation, and tests.

* **[main.py](file:///C:/Users/hello/Desktop/DELL/main.py)**: The FastAPI web application containing all API endpoints, CORS configurations, and global error handling rules.
* **[config.py](file:///C:/Users/hello/Desktop/DELL/config.py)**: Configuration loader that reads from `.env` and exports settings, logging handlers, and custom exceptions.
* **[schemas.py](file:///C:/Users/hello/Desktop/DELL/schemas.py)**: Pydantic validation schemas defining data models for workflows, graphs, knowledge steps, and positions.
* **[llm_client.py](file:///C:/Users/hello/Desktop/DELL/llm_client.py)**: A wrapper client that handles connection pooling, retries, and API calls to Groq.
* **[run_pipeline.py](file:///C:/Users/hello/Desktop/DELL/run_pipeline.py)**: CLI entrypoint script to execute the pipeline end-to-end.
* **[pipeline/](file:///C:/Users/hello/Desktop/DELL/pipeline)**: Contains stage implementation modules.
  * **[stage1_extraction.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage1_extraction.py)**: Extract raw text from files.
  * **[stage2_markdown.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage2_markdown.py)**: Normalize text into Markdown.
  * **[stage3_workflow.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage3_workflow.py)**: Core workflow step extraction (LLM).
  * **[stage4_knowledge.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage4_knowledge.py)**: Step semantic metadata generation (LLM).
  * **[stage5_graph.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage5_graph.py)**: Maps steps to Graph JSON (nodes & edges).
  * **[stage4_graph.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage4_graph.py)**: Legacy forwarder targeting Stage 5 Graph.
  * **[stage6_mermaid.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage6_mermaid.py)**: Compiles graphs to Mermaid markup.
  * **[stage5_mermaid.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage5_mermaid.py)**: Legacy forwarder targeting Stage 6 Mermaid.
  * **[stage7_presentation.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage7_presentation.py)**: Orchestrates presentations output generation.
  * **[presentation/](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation)**: Core presentation encoders.
    * **[layout.py](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/layout.py)**: Node spatial coordinates solver.
    * **[layout_worker.js](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/layout_worker.js)**: Subprocess Javascript file resolving Dagre layouts.
    * **[html_generator.py](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/html_generator.py)**: Generates self-contained interactive web dashboards.
    * **[pdf_generator.py](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/pdf_generator.py)**: Programmatic ReportLab vector PDF builder.
    * **[pptx_generator.py](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/pptx_generator.py)**: Visual python-pptx PowerPoint builder.
* **[frontend/](file:///C:/Users/hello/Desktop/DELL/frontend)**: Single Page Application (React Flow client).
  * **[index.html](file:///C:/Users/hello/Desktop/DELL/frontend/index.html)**: Main HTML entry point containing mounting nodes and scripts.
  * **[src/App.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/App.jsx)**: Main layout manager coordinating React Flow canvas, node drawers, and file upload views.
  * **[src/WorkflowGraph.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/WorkflowGraph.jsx)**: React Flow renderer mapping position models to visual canvas components.
  * **[src/NodePanel.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/NodePanel.jsx)**: Off-canvas sliding metadata detail drawer.
  * **[src/SearchBar.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/SearchBar.jsx)**: Global search index bar with highlighting capability.
* **[prompts/](file:///C:/Users/hello/Desktop/DELL/prompts)**: System instructions for LLM execution context.
* **[tests/](file:///C:/Users/hello/Desktop/DELL/tests)**: Verification suites checking API interfaces, stages, and layout engines.

---

## 3. Technology Stack & Core Dependencies

The system integrates specialized libraries for processing, layout, rendering, and validation:

| Core Technology | Module / Domain | Usage in Project |
| :--- | :--- | :--- |
| **FastAPI & Uvicorn** | Backend API | Web server exposing pipeline stages and process endpoints. |
| **PyMuPDF (fitz)** | Text Ingestion | Extracts structural text blocks from selectable PDF pages. |
| **EasyOCR** | OCR Ingestion | Converts scanned documents/images into unstructured strings. |
| **python-docx** | Document Ingestion | Parses XML-based Microsoft Word files. |
| **OpenAI Python SDK** | LLM Client | Communicates with the Groq API endpoint. |
| **Pydantic v2** | Data Typing | Enforces contracts for schemas and performs serialization. |
| **Tenacity** | Resiliency | Orchestrates exponential backoff on API rate limits and structural errors. |
| **Dagre (via Node.js)** | Coordinates Layout | Solves top-down topological node distributions. |
| **NetworkX** | Layout Fallback | Computes topological layered node structures mathematically if Node is absent. |
| **ReportLab** | PDF Generation | Draws custom vector drawings and layout grids in PDFs. |
| **python-pptx** | PowerPoint | Instantiates native editable PowerPoint shapes and slide blocks. |
| **React Flow (@xyflow/react)** | Web Rendering | Interactive vector rendering canvas. |
| **Vite** | Frontend Tooling | Static compiler producing optimized single-file bundles. |

---

## 4. Pipeline Stages: Deep-Dive Implementation

### Stage 1: Document Text Extraction
* **Source File**: [stage1_extraction.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage1_extraction.py)
* **API Entry**: `POST /stage1`
* **Workflow**:
  1. Inspects file signature/extension.
  2. If PDF: Inspects page streams for selectable text fonts. If selectable characters are found, extracts text programmatically. If pages are empty or contain only raster images, it uses PyMuPDF to render pages to high-resolution JPEG streams, running `easyocr.Reader` to compile page-wise OCR text blocks.
  3. If DOCX: Uses `docx.Document` to loop through all paragraphs and table cells, appending text to preserve structural order.
  4. If PNG/JPG/JPEG: Executes EasyOCR directly.
* **Returns**: Writes raw text strings to `outputs/raw_text.txt`.

### Stage 2: Markdown Normalization
* **Source File**: [stage2_markdown.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage2_markdown.py)
* **API Entry**: `POST /stage2`
* **Workflow**:
  1. Reads `raw_text.txt`.
  2. Processes text using a series of deterministic regular expressions.
  3. Identifies document headings, trims excessive carriage returns, normalizes bullet/numbered lists to standard indent formats, and strips out margin headers/footers.
* **Returns**: Writes standardized document formatting to `outputs/document.md`.

### Stage 3: Workflow Extraction (LLM-based)
* **Source File**: [stage3_workflow.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage3_workflow.py)
* **API Entry**: `POST /stage3`
* **Workflow**:
  1. Reads [stage3_prompt.txt](file:///C:/Users/hello/Desktop/DELL/prompts/stage3_prompt.txt) and `document.md`.
  2. Passes the document context to the [LLMClient](file:///C:/Users/hello/Desktop/DELL/llm_client.py).
  3. Targets the Pydantic schema model [Workflow](file:///C:/Users/hello/Desktop/DELL/schemas.py#L21-L24):
     ```python
     class StepTransition(BaseModel):
         next_step: int
         condition: Optional[str] = None
     
     class WorkflowStep(BaseModel):
         id: int
         action: str
         actor: Optional[str] = None
         input: Optional[str] = None
         output: Optional[str] = None
         condition: Optional[str] = None
         next_step: Optional[int] = None
         transitions: Optional[List[StepTransition]] = None
     ```
  4. Automatic Reasoning Block Cleaning: If the response is generated by a reasoning model (e.g. `qwen/qwen3-32b`), it often contains `<think>...</think>` blocks. The code extracts only the JSON string outside these markers:
     ```python
     if "<think>" in response_text:
         response_text = response_text.split("</think>")[-1].strip()
     ```
  5. Tenacity Integration: Uses exponential backoff to handle JSON failures:
     ```python
     @retry(
         stop=stop_after_attempt(3),
         wait=wait_exponential(multiplier=1, min=2, max=10),
         retry=retry_if_exception_type((InvalidJSONError, APIError)),
         reraise=True
     )
     ```
* **Returns**: Parsed JSON file `outputs/workflow.json`.

### Stage 4: Knowledge Enrichment (LLM-based)
* **Source File**: [stage4_knowledge.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage4_knowledge.py)
* **API Entry**: `POST /stage4` (Default mode)
* **Workflow**:
  1. Combines `workflow.json` with the original `document.md` source text.
  2. Executes queries against Groq using [knowledge_prompt.txt](file:///C:/Users/hello/Desktop/DELL/prompts/knowledge_prompt.txt).
  3. Targets the [WorkflowKnowledge](file:///C:/Users/hello/Desktop/DELL/schemas.py#L64-L68) schema, enriching every individual step with:
     * `summary`: 1–2 sentences for tooltip previews.
     * `description`: In-depth details for side panels.
     * `purpose`: Rationale behind the task.
     * `activities`: Detailed sub-steps checklist.
     * `possible_outcomes`: Logical result outcomes.
     * `important_notes` & `related_documents`.
  4. Applied cleaning: Sanitizes reasoning `<think>` outputs and validates structure.
* **Returns**: Writes metadata details to `outputs/workflow_knowledge.json`.

### Stage 5: Workflow Graph Generation
* **Source File**: [stage5_graph.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage5_graph.py)
* **API Entry**: `POST /stage4?mode=graph` (Legacy endpoint)
* **Workflow**:
  1. Performs a deterministic translation from `workflow.json` into nodes and edges:
     * Nodes: Set `id` as `"S" + str(step.id)` and `label` as `step.action`.
     * Edges: Evaluates both legacy `step.next_step` and the newer `step.transitions` array to construct links, preserving transition conditions as edge labels.
  2. Validates output structure against the [Graph](file:///C:/Users/hello/Desktop/DELL/schemas.py#L44-L46) schema.
* **Returns**: Serialized JSON to `outputs/graph.json`.

### Stage 6: Mermaid Diagram Generation
* **Source File**: [stage6_mermaid.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage6_mermaid.py)
* **API Entry**: `POST /stage5` (Legacy endpoint)
* **Workflow**:
  1. Reads `graph.json`.
  2. Builds TD (Top-Down) Mermaid diagram string:
     * Maps nodes: `S1[Action text...]`
     * Maps edges: `S1 -->|Condition| S2` or `S1 --> S2` if the condition is null.
* **Returns**: Code block output to `outputs/workflow.mmd`.

### Stage 7: Presentation Layer Generation
* **Source File**: [stage7_presentation.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage7_presentation.py)
* **API Entry**: `POST /stage7` / `POST /process`
* **Workflow**: Solves coordinates positioning, and generates three client formats: HTML, PDF, and PPTX.

---

## 5. Presentation Layer Layout & Format Renderers

### Coordinate Layout Engine
* **Source File**: [layout.py](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/layout.py)
* **Logic**:
  1. **Primary Solver (Dagre Subprocess)**: Spawns a Node.js process using [layout_worker.js](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/layout_worker.js). It pipes the graph JSON data into Dagre, resolving the structure with standard separation metrics (`ranksep=120`, `nodesep=80`, `width=180`, `height=80`).
  2. **NetworkX Hierarchical Layer Fallback**: If Node.js is missing or Dagre errors out, the solver imports Python's `networkx` library. It calculates hierarchy groups using topological generations or BFS (if cycles exist), aligning nodes in layered x/y columns.
  3. **Grid Fallback**: If NetworkX fails, it falls back to a simple grid layout.

---

### Format 1: Self-Contained Interactive HTML (`workflow.html`)
* **Source File**: [html_generator.py](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/html_generator.py)
* **Logic**:
  1. Triggers compilation of the Vite React application:
     `npm run build` in the `frontend/` directory.
  2. Vite compiles all assets, JavaScript, and styles into a single file `frontend/dist/index.html`.
  3. The Python script reads this HTML file and locates the JSON injection block:
     `<script id="workflow-data" type="application/json">`
  4. It stringifies the graph layout positions and semantic knowledge JSON, inserting it into the script tag.
  5. **Bypass / Fallback Template**: If npm is missing, it injects the data into a pre-coded Cytoscape.js template via CDN, ensuring the pipeline remains functional.
* **Result**: `outputs/workflow.html` (Double-clickable and offline-capable).

---

### Format 2: Vector PDF Report (`workflow.pdf`)
* **Source File**: [pdf_generator.py](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/pdf_generator.py)
* **Logic**:
  1. Uses **ReportLab Platypus** layout schemas.
  2. Computes coordinate bounding boxes and scales down the workflow graph to fit exactly on an A4 page width.
  3. Draws the graph inside a vector `Drawing` flowable:
     * Nodes: Rounded white rectangles with colored borders based on incoming degrees (e.g., start node vs standard node).
     * Edges: Lines with arrow heads and condition text labels drawn centered on path midpoints.
  4. Outputs a tabular report of the workflow step details on subsequent pages, using `ParagraphStyle` wrapping.
* **Result**: `outputs/workflow.pdf` (Printable vector document).

---

### Format 3: Editable PowerPoint Slide Deck (`workflow.pptx`)
* **Source File**: [pptx_generator.py](file:///C:/Users/hello/Desktop/DELL/pipeline/presentation/pptx_generator.py)
* **Logic**:
  1. Uses `python-pptx` to construct a 16:9 widescreen presentation.
  2. Slide 1: Main Title Slide.
  3. Slide 2: Workflow Overview table containing Step ID, Actions, Actors, and Key Outcomes.
  4. Slide 3: Visual Flowchart Slide. Scales coordinates and draws shapes (`MSO_SHAPE.ROUNDED_RECTANGLE`) and lines (`MSO_CONNECTOR.STRAIGHT`).
  5. Slide 4+: Step-by-Step Slide Carousel. Instantiates one slide per workflow step, detailing its description, activities, outcomes, and notes.
* **Result**: `outputs/workflow.pptx` (Fully editable slides).

---

## 6. Frontend Dashboard Architecture

The frontend is designed to run in two modes:
1. **Dynamic Dev Mode**: Connects to the FastAPI backend to upload files and display processing logs.
2. **Self-Contained Mode**: Parses the pre-injected JSON payload from the HTML file.

```
                  +-----------------------------------+
                  |             index.html            |
                  |  <script id="workflow-data">      |
                  +-----------------+-----------------+
                                    |
                                    v
                  +-----------------+-----------------+
                  |             App.jsx               |
                  |  Reads injected data / uploads    |
                  +--------+-----------------+--------+
                           |                 |
                           v                 v
            +--------------+---+     +-------+----------+
            |WorkflowGraph.jsx |     |  NodePanel.jsx   |
            | React Flow canvas|     |  Sidebar detail  |
            +------------------+     +------------------+
```

### Components
* **[App.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/App.jsx)**: Manages application state. If it detects a valid payload inside the script tag at startup, it skips the upload view and goes directly to display mode.
* **[WorkflowGraph.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/WorkflowGraph.jsx)**: Wraps React Flow. Features:
  * Custom node renderers with conditional border designs.
  * Zoom and pan controls.
  * Node click event handlers that set the active node context.
* **[NodePanel.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/NodePanel.jsx)**: Sidebar panel detailing the currently selected step (purpose, activities, outcomes, and notes).
* **[SearchBar.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/SearchBar.jsx)**: Fuzzy search box that highlights matching canvas nodes and filters list results.

---

## 7. Backend API Endpoints & Exceptions

### Endpoint Mapping

* **`GET /health`**: Returns system availability status.
* **`POST /stage1`**: File Upload -> Stage 1 Parser -> Returns raw text.
* **`POST /stage2`**: Raw Text File -> Deterministic Parser -> Returns clean Markdown.
* **`POST /stage3`**: Markdown File -> Groq LLM -> Returns structured JSON.
* **`POST /stage4`**: Workflow JSON -> Groq LLM -> Returns semantic knowledge JSON.
* **`POST /stage4?mode=graph`**: Workflow JSON -> Deterministic Graph Generator -> Returns Graph JSON.
* **`POST /stage5`**: Graph JSON -> Deterministic Parser -> Returns Mermaid diagram syntax.
* **`POST /stage7`**: Multipart upload (`graph_file`, `knowledge_file`) -> presentation builders -> Returns presentation download links.
* **`POST /process`**: Orchestrates stages 1 to 7 sequentially. Returns the full output mapping (and injects coordinates solved by the Layout Engine into the returned graph nodes to ensure correct layout positioning on the frontend canvas).
* **`GET /samples/{filename}`**: Serves sample test files.
* **`GET /outputs/{filename}`**: Serves compiled presentation outputs.

### Exception Handler Configurations
FastAPI matches pipeline errors to specific HTTP status codes to prevent generic backend crashes:

* `UnsupportedFileError` / `InvalidFileError` / `CorruptedFileError`: Returns `400 Bad Request`.
* `EmptyDocumentError` / `InvalidJSONError`: Returns `422 Unprocessable Entity`.
* `APITimeoutError`: Returns `504 Gateway Timeout`.
* `APIRateLimitError`: Returns `429 Too Many Requests`.
* `APIError` / `PDFGenerationError` / `PPTXGenerationError`: Returns `502 Bad Gateway` / `500 Internal Server Error`.

---

## 8. Setup & Development Instructions

### Prerequisites
* Python 3.10+
* Node.js & npm (Required to build the React frontend)
* PyMuPDF dependencies

### Environment Settings (`.env`)
Create a `.env` file in the root directory:
```ini
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
GROQ_API_BASE_URL=https://api.groq.com/openai/v1
MODEL_NAME=qwen/qwen3-32b
RETRY_COUNT=3
OUTPUT_DIR=outputs
LOG_LEVEL=INFO
```

### Running the API Server
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Running the Command Line Interface (CLI)
```bash
python run_pipeline.py sample.pdf
```

### Building the Frontend Assets
To recompile the React Single Page Application for static distribution:
```bash
cd frontend
npm install
npm run build
```

---

## 9. Testing Strategy

The project features comprehensive pytest unit and integration coverage located in the `tests/` directory:

* **[test_stage1.py](file:///C:/Users/hello/Desktop/DELL/tests/test_stage1.py)**: Tests file detection logic, PyMuPDF text extraction, Word document extraction, and OCR fallbacks.
* **[test_stage2.py](file:///C:/Users/hello/Desktop/DELL/tests/test_stage2.py)**: Verifies regex patterns and deterministic Markdown conversions.
* **[test_stage3.py](file:///C:/Users/hello/Desktop/DELL/tests/test_stage3.py)**: Mocks Groq API calls, verifies schema extraction, and checks Tenacity retry logic.
* **[test_stage4_knowledge.py](file:///C:/Users/hello/Desktop/DELL/tests/test_stage4_knowledge.py)**: Verifies LLM semantic knowledge extraction and cleaning of `<think>` tags.
* **[test_layout.py](file:///C:/Users/hello/Desktop/DELL/tests/test_layout.py)**: Checks coordinates calculation, Dagre worker execution, and NetworkX fallbacks.
* **[test_html_generator.py](file:///C:/Users/hello/Desktop/DELL/tests/test_html_generator.py)**: Verifies that data payload injection works.
* **[test_pdf_generator.py](file:///C:/Users/hello/Desktop/DELL/tests/test_pdf_generator.py)**: Checks ReportLab vector shapes rendering.
* **[test_pptx_generator.py](file:///C:/Users/hello/Desktop/DELL/tests/test_pptx_generator.py)**: Checks PPTX slide layout and table construction.
* **[test_api.py](file:///C:/Users/hello/Desktop/DELL/tests/test_api.py)**: Runs FastAPI TestClient checks across all endpoints.

Execute tests using:
```bash
pytest -v
```

---

## 10. AI Onboarding Summary

When onboarded to work on this repository:
1. **Pydantic Schemas**: Verify any workflow changes against [schemas.py](file:///C:/Users/hello/Desktop/DELL/schemas.py).
2. **Deterministic Stages**: Keep Stages 1, 2, 5, 6, and 7 strictly deterministic. Do not introduce LLM calls outside of Stages 3 and 4.
3. **Data Injections**: Note that `workflow.html` is generated by compiling the React frontend and injecting JSON data. To change its UI, modify [App.jsx](file:///C:/Users/hello/Desktop/DELL/frontend/src/App.jsx) and run `npm run build`.
4. **Retry & Backoff**: Ensure API requests use `LLMClient` to benefit from pre-configured retry rules.
