# Document-to-Workflow Pipeline

A production-ready, modular, deterministic document-to-workflow pipeline in Python. It ingests documents (selectable or scanned PDFs, images, DOCX) and processes them through seven independent, testable stages to generate clean Mermaid.js flowchart diagrams and rich interactive presentations (HTML, vector PDF, PowerPoint PPTX).

---

## Architecture Diagram

```
Input Document (PDF, DOCX, PNG, JPG, JPEG)
       │
       ▼
Stage 1: Document Text Extraction ────────────────► Generates raw_text.txt
       │
       ▼
Stage 2: Markdown Normalization ──────────────────► Generates document.md
       │
       ▼
Stage 3: Workflow JSON Extraction (Groq LLM) ─────► Generates workflow.json
       │
       ▼
Stage 4: Knowledge Generation (Groq LLM) ─────────► Generates workflow_knowledge.json
       │
       ▼
Stage 5: Workflow Graph Generation ───────────────► Generates graph.json
       │
       ▼
Stage 6: Mermaid Diagram Generation ──────────────► Generates workflow.mmd
       │
       ▼
Stage 7: Presentation Layer Generation ───────────► Generates workflow.html, workflow.pdf, workflow.pptx
```

### Stage Responsibilities
1. **Stage 1 (Text Extraction)**: Determines page selectable text using **PyMuPDF**. If none exists (scanned), converts pages to image bytes and runs **EasyOCR**. DOCX uses **python-docx**. Located at [stage1_extraction.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage1_extraction.py).
2. **Stage 2 (Markdown Normalization)**: Purely deterministic Python parser that trims whitespace, groups sections into Markdown headings, normalizes lists, and filters scanned document margin/OCR artifacts. Located at [stage2_markdown.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage2_markdown.py).
3. **Stage 3 (Workflow Extraction)**: Utilizes the official **OpenAI SDK** configured for **Groq API** with `temperature = 0`. Automatically detects and strips `<think>...</think>` reasoning blocks (like those output by Qwen/DeepSeek models) to avoid JSON parse errors. Leverages **Pydantic** validation and **Tenacity** exponential backoff retries (up to 3 times) to generate structured workflow JSON. Located at [stage3_workflow.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage3_workflow.py).
4. **Stage 4 (Knowledge Generation)**: Uses **Groq API** to enrich the extracted workflow steps with deep contextual semantic metadata (detailed titles, summaries, descriptions, purposes, activities, possible outcomes, important notes, and related documents), outputting `workflow_knowledge.json`. Automatically handles and strips internal reasoning blocks from the LLM response before parsing. Located at [stage4_knowledge.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage4_knowledge.py).
5. **Stage 5 (Graph Generation)**: A deterministic module converting step objects into structured node (`S1`, `S2`) and edge representations, transforming condition rules into edge labels. Located at [stage5_graph.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage5_graph.py).
6. **Stage 6 (Mermaid Diagram Generation)**: Translates the graph data representation into valid Mermaid `flowchart TD` text. Located at [stage6_mermaid.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage6_mermaid.py).
7. **Stage 7 (Presentation Layer)**: Generates high-fidelity visual and document representations of the workflow. Computes coordinate layouts and exports:
   - **Interactive Web Page (`workflow.html`)**: A responsive React Flow canvas that supports pan, zoom, nodes search, and a detail drawer. Compiled from the React frontend or falls back to Cytoscape.js.
   - **Vector PDF (`workflow.pdf`)**: A multi-page high-quality vector PDF containing structural diagrams and tabular detailed reports.
   - **PowerPoint Presentation (`workflow.pptx`)**: An editable PowerPoint slide deck containing visually laid out steps and shapes for presentations.
   Located at [stage7_presentation.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage7_presentation.py).

---

## Setup & Installation

### Prerequisites
- Python 3.10+ (Tested on Python 3.13.5)
- pip package manager
- Node.js & npm (Required for building/compiling the frontend React Flow layout)

---

### Step-by-Step Installation

#### 1. Download/Clone the Repository
Clone the repository using git:
```bash
git clone https://github.com/ekakshagr/workflow-generator.git
cd workflow-generator
```
*Alternatively, download the source code as a ZIP archive from the repository page, extract it locally, and open a terminal inside the extracted directory.*

#### 2. Set Up a Python Virtual Environment
We highly recommend using a virtual environment to manage project dependencies:
* **On Windows (PowerShell/CMD):**
  ```powershell
  python -m venv venv
  .\venv\Scripts\activate
  ```
* **On macOS/Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

#### 3. Install Python Dependencies
Install the required packages listed in `requirements.txt`:
```bash
pip install -r requirements.txt
```

#### 4. Set Up Frontend Assets
Install Node modules and compile the React Single Page Application (SPA):
```bash
cd frontend
npm install
npm run build
cd ..
```
*Note: The FastAPI backend serves the compiled Single Page App statically from `frontend/dist/index.html` at the root url (`/`). The compilation step is necessary for the dashboard to render.*

---

### Obtaining a Groq API Key
1. Go to the [Groq Console](https://console.groq.com/).
2. Create an account or sign in.
3. Navigate to **API Keys** in the sidebar.
4. Click **Create API Key**, name your key, copy the key value, and save it securely.

---

### Environment Configuration
Create a `.env` file in the project root directory (you can copy the provided `.env.example` file):
```ini
# Groq API Configuration
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxx
GROQ_API_BASE_URL=https://api.groq.com/openai/v1

# Pipeline Configurations
MODEL_NAME=llama-3.3-70b-versatile
RETRY_COUNT=3
OUTPUT_DIR=outputs
LOG_LEVEL=INFO
```
*Note: Configured models on Groq include `llama-3.3-70b-versatile` (highly recommended for speed), and `llama-3.1-8b-instant`.*

---

## Running the Application

### 1. Run the FastAPI Web Application & UI
Start the backend web server:
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
Once started:
* **Interactive UI**: Open your browser and navigate to **[http://127.0.0.1:8000](http://127.0.0.1:8000)** to access the Document-to-Workflow ingestion dashboard.
* **API Documentation**: Navigate to **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)** to view the interactive OpenAPI Swagger documentation.

### 2. Standalone End-to-End CLI Pipeline
You can also run the full conversion pipeline directly from the command line:
```bash
python run_pipeline.py <input_file_path>
```
*Example:*
```bash
python run_pipeline.py sample.pdf
```
This runs all 7 stages and outputs the generated files (`workflow.html`, `workflow.pdf`, `workflow.pptx`, `graph.json`, `workflow_knowledge.json`) directly into the `outputs/` directory.

### 3. Standalone Stage-by-Stage CLI Execution
Each stage can also be run independently from the command line:
* **Stage 1 (Extraction):**
  ```bash
  python pipeline/stage1_extraction.py <input_file_path>
  ```
* **Stage 2 (Normalization):**
  ```bash
  python pipeline/stage2_markdown.py outputs/raw_text.txt
  ```
* **Stage 3 (Workflow Extraction):**
  ```bash
  python pipeline/stage3_workflow.py outputs/document.md
  ```
* **Stage 4 (Knowledge Generation):**
  ```bash
  python pipeline/stage4_knowledge.py outputs/workflow.json outputs/document.md
  ```
* **Stage 5 (Graph Generation):**
  ```bash
  python pipeline/stage5_graph.py outputs/workflow.json
  ```
* **Stage 6 (Mermaid Rendering):**
  ```bash
  python pipeline/stage6_mermaid.py outputs/graph.json
  ```
* **Stage 7 (Presentation Generation):**
  ```bash
  python pipeline/stage7_presentation.py outputs/graph.json outputs/workflow_knowledge.json
  ```

### 4. Running Frontend in Development Mode
If you are developing or styling the React web interface:
```bash
cd frontend
npm run dev
```
This launches a Vite development server at **[http://localhost:5173](http://localhost:5173)**. The frontend is pre-configured to proxy API requests to the backend running at port 8000.

---

## API Endpoints Documentation

| Method | Endpoint | Description | Input | Output |
| :--- | :--- | :--- | :--- | :--- |
| **GET** | `/health` | Service health status check | None | `{"status": "healthy"}` |
| **POST** | `/stage1` | Ingests document file, returns extracted raw text | Multipart File | Plain Text (`raw_text.txt`) |
| **POST** | `/stage2` | Normalizes raw text into clean Markdown | Multipart File | Plain Text (`document.md`) |
| **POST** | `/stage3` | Parses markdown, queries Groq, returns Pydantic-validated workflow JSON | Multipart File | JSON (`workflow.json`) |
| **POST** | `/stage4` | Performs Knowledge Generation (or Graph Generation in legacy `mode=graph`) | Multipart File | JSON (`workflow_knowledge.json` or `graph.json`) |
| **POST** | `/stage5` | Translates graph nodes/edges into Mermaid flowchart | Multipart File | Plain Text (`workflow.mmd`) |
| **POST** | `/stage7` | Computes visual layout and compiles HTML, PDF, PPTX presentations | Multipart files: graph_file & knowledge_file | JSON containing downloadable URLs |
| **POST** | `/process` | Runs all stages end-to-end and returns all pipeline artifact links | Multipart File | JSON including diagram data, workflow metadata, and links to HTML/PDF/PPTX outputs |

---

## Testing

Run the entire test suite including unit, integration, schema validations, mock APIs, and error routes:
```bash
pytest -v
```

To run tests with code coverage:
```bash
pytest --cov=pipeline --cov=main tests/
```

---



