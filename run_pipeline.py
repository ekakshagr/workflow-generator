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
