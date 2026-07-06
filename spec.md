# Document-to-Workflow Pipeline — Specification

## Role

You are an expert AI Software Architect and Senior Python Engineer.

Your task is to design and implement a production-ready, modular, deterministic document-to-workflow pipeline.

The system must convert documents into structured workflow representations while maintaining deterministic behaviour, modularity, schema validation, logging, and clean software architecture.

Do not build a prototype. Build production-quality software.

---

## Project Goal

Implement a deterministic pipeline that converts documents into workflow diagrams.

The architecture must be:

```
Input Document
      ↓
Stage 1 — Document Text Extraction
      ↓
Stage 2 — Markdown Normalization
      ↓
Stage 3 — Workflow JSON Extraction
      ↓
Stage 4 — Workflow Graph Generation
      ↓
Stage 5 — Mermaid Diagram Generation
```

Each stage must:

- Have exactly one responsibility
- Accept one input
- Produce one output
- Be independently executable
- Be independently testable
- Be replaceable without affecting other stages

---

## Supported Input Formats

- PDF
- PNG
- JPG
- JPEG
- DOCX

---

## Output Files

Every intermediate stage must save its output.

```
raw_text.txt
      ↓
document.md
      ↓
workflow.json
      ↓
graph.json
      ↓
workflow.mmd
```

---

## Stage 1 — Document Text Extraction

Stage 1 should intelligently choose the extraction method based on the document type.

### PDF

Determine whether the PDF contains embedded text.

If yes:
- Use **PyMuPDF (fitz)**.
- Do NOT perform OCR.
- Extract text directly.

If the PDF is scanned (contains no selectable text):
- Convert pages into images.
- Run **EasyOCR**.
- Combine OCR results into a single text output.

### Images

Supported: png, jpg, jpeg

Use **EasyOCR**.

### DOCX

Use **python-docx**.

Extract text directly. Do not use OCR.

### Output

```
raw_text.txt
```

### Responsibilities

- Preserve reading order
- Preserve headings
- Preserve numbered lists
- Preserve bullet lists
- Preserve paragraph spacing

### Never

- Summarize
- Rewrite
- Infer
- Translate

---

## Stage 2 — Markdown Normalization

**Input:** `raw_text.txt`
**Output:** `document.md`

Implement using deterministic Python only. No LLM.

### Responsibilities

- Convert headings to Markdown
- Normalize whitespace
- Convert numbered lists
- Convert bullet lists
- Preserve ordering
- Remove OCR artefacts where deterministic

### Never

- Summarize
- Reorder
- Infer

---

## Stage 3 — Workflow Extraction

**Input:** `document.md`
**Output:** `workflow.json`

Use a Large Language Model hosted through the **Groq API**.

Do NOT use Ollama. Do NOT require local model installation.

Use the official OpenAI Python SDK configured for the Groq endpoint:

```python
from openai import OpenAI

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)
```

The API key must be loaded from `.env`.

Use `temperature = 0`. No streaming.

Implement a reusable `LLMClient`:

```python
class LLMClient:

    def generate(prompt: str) -> str:
        ...
```

Only Stage 3 may communicate with the LLM. All other stages must remain deterministic.

### Model Configuration

The model name must NOT be hardcoded. Store it inside `config.py`.

Preferred models (in order):

1. `qwen/qwen3-32b`
2. `meta-llama/llama-3.3-70b-versatile`
3. `meta-llama/llama-3.1-8b-instant`

The model should be replaceable by changing one configuration variable.

### JSON Schema

```json
{
  "workflow_name": "string",
  "steps": [
    {
      "id": integer,
      "action": "string",
      "actor": "string | null",
      "input": "string | null",
      "output": "string | null",
      "condition": "string | null",
      "next_step": integer | null
    }
  ]
}
```

### Rules

- Each numbered process = one step
- Preserve order
- Never merge steps
- Unknown values = null
- Never hallucinate
- Do not infer hidden logic

---

## Validation

Use Pydantic models.

Validate:

- `workflow.json`
- `graph.json`

If validation fails:

- Retry LLM generation automatically
- Maximum retries = 3
- Raise an exception after final failure

Use **Tenacity** for retries.

---

## Stage 4 — Graph Generation

**Input:** `workflow.json`
**Output:** `graph.json`

Implement using deterministic Python. No LLM.

### Schema

```json
{
  "nodes": [
    {
      "id": "S1",
      "label": "Receive Request"
    }
  ],
  "edges": [
    {
      "from": "S1",
      "to": "S2",
      "label": null
    }
  ]
}
```

### Rules

- Every workflow step becomes one node
- Every `next_step` becomes one edge
- Conditions become edge labels
- No inference

---

## Stage 5 — Mermaid Generation

**Input:** `graph.json`
**Output:** `workflow.mmd`

Implement using deterministic Python. No LLM.

### Generate

```text
flowchart TD

S1[Receive Request]
S2[Validate Request]

S1 --> S2
```

### Conditional example

```text
S2 -->|Approved| S3
```

---

## Logging

Log:

- Stage started
- Stage completed
- Execution time
- Output file
- Validation status
- Retries
- Errors

---

## Configuration

Create `config.py` containing:

- Groq API endpoint
- Model name
- Retry count
- Output directory
- Logging configuration

Load secrets from `.env`:

```
GROQ_API_KEY=xxxxxxxxxxxxxxxx
```

---

## Error Handling

Handle:

- Invalid PDF
- Corrupted PDF
- OCR failure
- Unsupported file
- Invalid JSON
- API timeout
- API rate limit
- Empty document

Raise meaningful custom exceptions.

---

## Folder Structure

```
project/
├── main.py
├── config.py
├── schemas.py
├── llm_client.py
├── pipeline/
│   ├── stage1_extraction.py
│   ├── stage2_markdown.py
│   ├── stage3_workflow.py
│   ├── stage4_graph.py
│   └── stage5_mermaid.py
├── utils/
├── prompts/
├── outputs/
├── tests/
└── README.md
```

---

## FastAPI

Expose:

- `POST /process`
- `POST /stage1`
- `POST /stage2`
- `POST /stage3`
- `POST /stage4`
- `POST /stage5`
- `GET /health`

Each stage must also be executable independently.

---

## Testing

Generate:

- Unit tests
- Integration tests
- Schema validation tests
- OCR tests
- API mocking tests
- Failure case tests

---

## Documentation

Generate a complete README including:

- Architecture
- Setup
- Installation
- Obtaining a Groq API key
- Configuring `.env`
- Running locally
- API documentation
- Testing
- Sample inputs
- Sample outputs

---

## Deterministic Behaviour

The system must produce identical outputs for identical inputs.

- Never introduce randomness.
- Never hallucinate information.
- Unknown values must always be null.
- Every transformation must be traceable.

---

## Final Requirement

Build the project incrementally.

Do not generate the entire project in one response.

Start with the project architecture and folder structure. Then implement one stage at a time. Each stage must be fully implemented, tested, and validated before moving to the next stage.

The final result should be production-quality software that is modular, deterministic, maintainable, and easily extensible.
