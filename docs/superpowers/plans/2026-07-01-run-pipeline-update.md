# Update run_pipeline.py for 7-Stage Execution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Update `run_pipeline.py` to support all seven stages of the pipeline, ensuring that CLI users generate `workflow_knowledge.json` as well as interactive `workflow.html`, vector `workflow.pdf`, and PowerPoint `workflow.pptx` presentations in the `outputs/` folder.

**Architecture:** We will modify the imports and step execution logic in `run_pipeline.py` to sequentially invoke the new Stage 4 (Knowledge) and Stage 7 (Presentation Layer) modules alongside the renamed Stage 5 (Graph) and Stage 6 (Mermaid) modules.

**Tech Stack:** Python 3.10+, FastAPI pipeline backend modules.

## Global Constraints
- Run all stages sequentially by default.
- Print output paths for all generated presentation formats (HTML, PDF, PPTX) at the end.
- Use exact Windows-compatible forward-slash file links.

---

### Task 1: Update run_pipeline.py

**Files:**
- Modify: `C:/Users/hello/Desktop/DELL/run_pipeline.py`

**Interfaces:**
- Consumes: `pipeline/stage1_extraction.py`, `pipeline/stage2_markdown.py`, `pipeline/stage3_workflow.py`, `pipeline/stage4_knowledge.py`, `pipeline/stage5_graph.py`, `pipeline/stage6_mermaid.py`, `pipeline/stage7_presentation.py`
- Produces: Generates all intermediate outputs and `outputs/workflow.html`, `outputs/workflow.pdf`, `outputs/workflow.pptx` in addition to `outputs/workflow.mmd`.

- [ ] **Step 1: Write code changes to run_pipeline.py**

Replace the existing contents of `C:/Users/hello/Desktop/DELL/run_pipeline.py` with:

```python
import sys
from pathlib import Path
import logging

# Ensure UTF-8 output encoding for consoles that do not default to it (e.g. Windows)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from pipeline.stage1_extraction import run_stage1
from pipeline.stage2_markdown import run_stage2
from pipeline.stage3_workflow import run_stage3
from pipeline.stage4_knowledge import run_stage4 as run_stage4_knowledge
from pipeline.stage5_graph import run_stage5 as run_stage5_graph
from pipeline.stage6_mermaid import run_stage6 as run_stage6_mermaid
from pipeline.stage7_presentation import run_stage7

# Configure logging to display step progress in detail
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

def main():
    if len(sys.argv) < 2:
        print("Usage: python run_pipeline.py <path_to_your_document>")
        print("Example: python run_pipeline.py sample_doc.pdf")
        sys.exit(1)
        
    input_path = Path(sys.argv[1])
    if not input_path.exists():
        print(f"Error: Input file '{input_path}' not found.", file=sys.stderr)
        sys.exit(1)

    print(f"==================================================")
    print(f"Starting Document-to-Workflow Pipeline")
    print(f"Input: {input_path}")
    print(f"==================================================")

    try:
        print("\n[Step 1/7] Extracting document text...")
        raw_text_file = run_stage1(input_path)
        print(f"✔ Done. Output saved to: {raw_text_file}")

        print("\n[Step 2/7] Normalizing to Markdown...")
        markdown_file = run_stage2(raw_text_file)
        print(f"✔ Done. Output saved to: {markdown_file}")

        print("\n[Step 3/7] Extracting workflow structures (Groq LLM)...")
        workflow_file = run_stage3(markdown_file)
        print(f"✔ Done. Output saved to: {workflow_file}")

        print("\n[Step 4/7] Generating knowledge semantic metadata (Groq LLM)...")
        knowledge_file = run_stage4_knowledge(workflow_file, markdown_file)
        print(f"✔ Done. Output saved to: {knowledge_file}")

        print("\n[Step 5/7] Generating graph components...")
        graph_file = run_stage5_graph(workflow_file)
        print(f"✔ Done. Output saved to: {graph_file}")

        print("\n[Step 6/7] Rendering Mermaid.js flowchart...")
        mermaid_file = run_stage6_mermaid(graph_file)
        print(f"✔ Done. Output saved to: {mermaid_file}")

        print("\n[Step 7/7] Generating presentation formats (HTML, PDF, PPTX)...")
        presentation_files = run_stage7(graph_file, knowledge_file)
        print(f"✔ Done. Generated files:")
        for fmt, path in presentation_files.items():
            print(f"   - {fmt.upper()}: {path}")

        print(f"\n==================================================")
        print(f"🎉 Pipeline Execution Completed Successfully!")
        print(f"==================================================")
        print(f"Find your final diagram at: {mermaid_file}\n")
        
        print("--- Generated Mermaid Diagram ---")
        with open(mermaid_file, "r", encoding="utf-8") as f:
            print(f.read())
        print("---------------------------------")

    except Exception as e:
        print(f"\n❌ Pipeline failed during execution: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify modified code runs on a mockup/dummy workflow test case**

Run the tests to make sure no existing logic is broken:
Run: `pytest tests/test_stage4_knowledge.py tests/test_stage5.py -v`
Expected: PASS

- [ ] **Step 3: Commit the changes**

Run:
```bash
git add run_pipeline.py docs/superpowers/specs/2026-07-01-run-pipeline-update-design.md docs/superpowers/plans/2026-07-01-run-pipeline-update.md
git commit -m "feat: update run_pipeline.py to execute new 7-stage pipeline"
```
