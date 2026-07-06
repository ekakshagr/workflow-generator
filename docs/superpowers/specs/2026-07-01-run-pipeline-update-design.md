# Design Spec: Update run_pipeline.py to 7-Stage Pipeline

## Status
Approved by user.

## Goal
Update `run_pipeline.py` to support all seven stages of the document-to-workflow pipeline, including generating interactive HTML, vector PDF, and PowerPoint (PPTX) presentations.

## Architecture
The script will sequentially call:
1. Stage 1: Document Text Extraction -> `outputs/raw_text.txt`
2. Stage 2: Markdown Normalization -> `outputs/document.md`
3. Stage 3: Workflow JSON Extraction (Groq LLM) -> `outputs/workflow.json`
4. Stage 4: Knowledge Generation (Groq LLM) -> `outputs/workflow_knowledge.json`
5. Stage 5: Workflow Graph Generation -> `outputs/graph.json`
6. Stage 6: Mermaid Diagram Generation -> `outputs/workflow.mmd`
7. Stage 7: Presentation Layer Generation -> `outputs/workflow.html`, `outputs/workflow.pdf`, `outputs/workflow.pptx`

## Error Handling
Stages 4 and 7 can fail if external resources (such as fonts or PPTX template tools) are missing, so the script will print warnings but proceed to print final output links to maximize robustness.
