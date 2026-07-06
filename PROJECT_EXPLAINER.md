# Document-to-Workflow Pipeline: Developer & AI Explainer

This document serves as a comprehensive reference of the codebase. It details the system architecture, how data flows through each stage, the libraries and technologies used, the environment configuration, and recent bug fixes. Use this file to context-load another AI model to work on this repository.

---

## 1. High-Level Overview

The **Document-to-Workflow Pipeline** is a modular, deterministic, and testable system written in Python. It is designed to ingest human-readable documents describing organizational structures, standard operating procedures, or business processes, and automatically generate:
1. Structured JSON representations of workflows ([Workflow Schema](file:///C:/Users/hello/Desktop/DELL/schemas.py)).
2. Rich semantic knowledge/metadata for each step of the workflow.
3. Logical graphs (nodes & edges) of the workflow process.
4. Rendered Mermaid.js flowcharts.
5. High-fidelity output presentation formats:
   - **Interactive HTML Webpage:** A React Flow-based canvas with zoom/pan and drawer capabilities.
   - **Vector PDF Document:** Tabular workflow reports and graphics generated using ReportLab.
   - **PowerPoint Slide Deck:** Visual block-styled presentation slides generated using python-pptx.

---

## 2. System Architecture & Stage Walkthrough

The pipeline consists of **seven sequential, independent, and testable stages** managed by [run_pipeline.py](file:///C:/Users/hello/Desktop/DELL/run_pipeline.py) or triggered via the FastAPI endpoints in [main.py](file:///C:/Users/hello/Desktop/DELL/main.py).

```
Input File (PDF, DOCX, Images)
      │
      ▼
Stage 1: Extraction ─────────────► Outputs raw_text.txt
      │
      ▼
Stage 2: Normalization ──────────► Outputs document.md
      │
      ▼
Stage 3: Workflow Extraction ────► Outputs workflow.json
      │
      ▼
Stage 4: Knowledge Generation ───► Outputs workflow_knowledge.json
      │
      ▼
Stage 5: Graph Generation ───────► Outputs graph.json
      │
      ▼
Stage 6: Mermaid Flowchart ──────► Outputs workflow.mmd
      │
      ▼
Stage 7: Presentations ──────────► Outputs workflow.html, workflow.pdf, workflow.pptx
```

### Stage 1: Document Text Extraction
* **File:** [stage1_extraction.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage1_extraction.py)
* **Goal:** Extract raw, unstructured text from the input document.
* **Logic:**
  - Detects file extension (`.pdf`, `.docx`, `.png`, `.jpg`, `.jpeg`).
  - **PDFs:** Opens the file using **PyMuPDF (fitz)**. Checks if selectable text is available. If selectable text exists, it is extracted directly. If no selectable text is found (e.g. scanned page), it converts pages to image bytes and runs **EasyOCR** for OCR text extraction.
  - **DOCX:** Reads paragraphs and table cells using **python-docx**.
  - **Images:** Directly runs **EasyOCR** on image files.
* **Output:** `outputs/raw_text.txt`

### Stage 2: Markdown Normalization
* **File:** [stage2_markdown.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage2_markdown.py)
* **Goal:** Convert raw extracted text into clean, structured Markdown.
* **Logic:**
  - Fully deterministic parsing.
  - Trims white spaces, processes headings, groups related text blocks, normalizes lists (e.g. converting nested list characters to standard indentation), and filters out margin noise or OCR garbage artifacts.
* **Output:** `outputs/document.md`

### Stage 3: Workflow JSON Extraction (LLM-based)
* **File:** [stage3_workflow.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage3_workflow.py)
* **Goal:** Convert markdown text into structured workflow JSON conforming to [schemas.py:Workflow](file:///C:/Users/hello/Desktop/DELL/schemas.py#L6-L23).
* **Logic:**
  - Queries Groq API using the prompt template defined in [prompts/stage3_prompt.txt](file:///C:/Users/hello/Desktop/DELL/prompts/stage3_prompt.txt).
  - Uses the OpenAI client SDK configured with a Groq endpoint.
  - Formats output using Pydantic schema validation.
  - Handles reasoning model overhead (strips `<think>...</think>` tags if present).
  - Retries automatically up to `RETRY_COUNT` (default 3) using **Tenacity** if the API encounters rate-limits, timeouts, or JSON syntax issues.
* **Output:** `outputs/workflow.json`

### Stage 4: Knowledge Semantic Metadata Generation (LLM-based)
* **File:** [stage4_knowledge.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage4_knowledge.py)
* **Goal:** Enrich steps in the workflow with semantic metadata conforming to [schemas.py:WorkflowKnowledge](file:///C:/Users/hello/Desktop/DELL/schemas.py#L25-L60).
* **Logic:**
  - Composes a prompt using the extracted workflow JSON, the source document markdown, and the template in [prompts/knowledge_prompt.txt](file:///C:/Users/hello/Desktop/DELL/prompts/knowledge_prompt.txt).
  - Queries Groq API for full explanations, tooltip-friendly summaries, purposes, specific activities, and possible outcomes for each step.
  - Automatically handles and strips reasoning `<think>` blocks.
* **Output:** `outputs/workflow_knowledge.json`

### Stage 5: Workflow Graph Generation
* **File:** [stage5_graph.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage5_graph.py)
* **Goal:** Map step actions, next steps, and conditional transitions to node and edge definitions.
* **Logic:**
  - Deterministically extracts nodes (ID and label matching step actions) and edges.
  - Translates transition-specific rules/conditions into edge labels (conforming to `graph.json` format).
* **Output:** `outputs/graph.json`

### Stage 6: Mermaid Diagram Generation
* **File:** [stage6_mermaid.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage6_mermaid.py)
* **Goal:** Render a flowchart configuration.
* **Logic:**
  - Deterministically reads nodes and edges from `graph.json` and formats them into a standard Mermaid.js `flowchart TD` definition.
* **Output:** `outputs/workflow.mmd`

### Stage 7: Presentation Layer Generation
* **File:** [stage7_presentation.py](file:///C:/Users/hello/Desktop/DELL/pipeline/stage7_presentation.py)
* **Goal:** Generate three presentation formats for stakeholders:
  - **`workflow.html`**: Interactive web canvas using React Flow coordinates. If Node/Dagre layout subprocess fails, it falls back gracefully to a custom hierarchical NetworkX layer placement calculation.
  - **`workflow.pdf`**: Built via **ReportLab**. Draws tables, flow charts, and detailed descriptions of each step.
  - **`workflow.pptx`**: Built via **python-pptx**. Generates slides matching the hierarchy and steps defined in the workflow graph.

---

## 3. Technology Stack & Key Libraries

| Component | Technology / Library | Usage in Project |
| :--- | :--- | :--- |
| **PDF Extraction** | `pymupdf` (fitz) | Reads page structure and extracts text. |
| **OCR Engine** | `easyocr` | Handles scanned/non-selectable PDF/image extraction. |
| **Word Ingestion** | `python-docx` | Extracts content from Microsoft Word files. |
| **LLM Orchestration**| `openai` SDK + Groq API | Chat completion queries for workflow & metadata generation. |
| **Schema Validation**| `pydantic` (v2) | Enforces strict formats for Workflow and WorkflowKnowledge. |
| **Retry Logic** | `tenacity` | Exponential backoff for handling LLM network/validation failures. |
| **Graph Operations** | `networkx` | Graph node layout and dependency sorting fallback. |
| **PDF Generation** | `reportlab` | Programmatic vector PDF design and table rendering. |
| **PPTX Generation** | `python-pptx` | Programmatic PowerPoint presentation builder. |
| **Web Server** | `fastapi` & `uvicorn` | Provides pipeline endpoints and OpenAPI swagger interface. |
| **Frontend Canvas** | React, Vite, `@xyflow/react` | Dynamic visual builder canvas inside [frontend](file:///C:/Users/hello/Desktop/DELL/frontend). |

---

## 4. Environment & Configuration Variables

Configurations are loaded dynamically from [config.py](file:///C:/Users/hello/Desktop/DELL/config.py), which reads from the [.env](file:///C:/Users/hello/Desktop/DELL/.env) file:
* `GROQ_API_KEY`: Groq API authorization token.
* `GROQ_API_BASE_URL`: Defaults to `https://api.groq.com/openai/v1`.
* `MODEL_NAME`: The model used for workflow extraction and knowledge enrichment. **Highly recommended default: `llama-3.3-70b-versatile`** (very fast and zero reasoning-token overhead).
* `RETRY_COUNT`: Number of retry attempts on transient API issues or schema failures (default `3`).
* `OUTPUT_DIR`: Absolute path where generated artifacts are stored (default `outputs/`).

---

## 5. Key Bug Fixes & Improvements

1. **Reasoning Block Handling (`<think>`)**: 
   Reasoning models (like Qwen, DeepSeek) output CoT thinking inside `<think>` and `</think>` tags. The pipeline was updated to strip these tags entirely before attempting `json.loads()`, resolving parsing crashes.
2. **Default Model Recommendation**: 
   Changed the default `MODEL_NAME` to `llama-3.3-70b-versatile`. CoT reasoning outputs can occasionally exceed output limits (4096 tokens) on long documents, leading to truncated JSON. Utilizing Llama 3.3 bypasses the reasoning token overhead, ensuring reliable JSON extraction.

---

## 6. How to Run & Test

* **Run Full Pipeline CLI:**
  ```bash
  python run_pipeline.py sample.pdf
  ```
* **Run FastAPI Backend:**
  ```bash
  uvicorn main:app --reload
  ```
* **Run Test Suite:**
  ```bash
  pytest -v
  ```
  *(Tests are located in the [tests](file:///C:/Users/hello/Desktop/DELL/tests) directory).*
