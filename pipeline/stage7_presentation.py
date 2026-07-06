import json
import logging
import time
from pathlib import Path

import config
from config import OUTPUT_DIR, InvalidJSONError, PipelineError
from schemas import Graph, WorkflowKnowledge

from pipeline.presentation.layout import compute_layout
from pipeline.presentation.html_generator import generate_html
from pipeline.presentation.pdf_generator import generate_pdf
from pipeline.presentation.pptx_generator import generate_pptx

logger = logging.getLogger("pipeline.stage7")

class MissingInputError(PipelineError):
    """Raised when required input files are missing."""
    pass

def run_stage7(graph_json_path: Path, knowledge_json_path: Path, output_dir: Path = OUTPUT_DIR) -> dict:
    """
    Runs Stage 7: Presentation Generation.
    Reads graph.json and workflow_knowledge.json, computes layout,
    and generates HTML, PDF, and PPTX outputs.
    """
    start_time = time.time()
    logger.info(f"Stage 7 (Presentation) started. Graph: {graph_json_path}, Knowledge: {knowledge_json_path}")

    # Validate inputs exist
    if not knowledge_json_path.exists():
        logger.error(f"Required input file missing: {knowledge_json_path}")
        raise MissingInputError(f"Required workflow knowledge file not found: {knowledge_json_path}")

    if not graph_json_path.exists():
        logger.error(f"Required input file missing: {graph_json_path}")
        raise MissingInputError(f"Required graph JSON file not found: {graph_json_path}")

    # Parse and validate knowledge using Pydantic
    try:
        with open(knowledge_json_path, "r", encoding="utf-8") as f:
            knowledge_data = json.load(f)
        knowledge_model = WorkflowKnowledge.model_validate(knowledge_data)
    except json.JSONDecodeError as je:
        logger.error(f"Failed to parse knowledge file as JSON: {je}")
        raise InvalidJSONError(f"Workflow knowledge file is not valid JSON: {je}")
    except Exception as e:
        logger.error(f"Workflow knowledge validation failed: {e}")
        raise InvalidJSONError(f"Workflow knowledge schema validation failed: {e}")

    # Parse and validate graph using Pydantic
    try:
        with open(graph_json_path, "r", encoding="utf-8") as f:
            graph_data = json.load(f)
        graph_model = Graph.model_validate(graph_data)
    except json.JSONDecodeError as je:
        logger.error(f"Failed to parse graph file as JSON: {je}")
        raise InvalidJSONError(f"Graph file is not valid JSON: {je}")
    except Exception as e:
        logger.error(f"Graph validation failed: {e}")
        raise InvalidJSONError(f"Graph schema validation failed: {e}")

    # 1. Compute layout positions once
    positions = compute_layout(graph_model)

    generated_files = {}
    output_dir.mkdir(parents=True, exist_ok=True)

    # 2. Generate HTML
    generate_html_flag = getattr(config, "GENERATE_HTML", True)
    if generate_html_flag:
        html_out = output_dir / "workflow.html"
        generate_html(graph_model, knowledge_model, positions, html_out)
        generated_files["html"] = html_out

    # 3. Generate PDF
    generate_pdf_flag = getattr(config, "GENERATE_PDF", True)
    if generate_pdf_flag:
        pdf_out = output_dir / "workflow.pdf"
        generate_pdf(graph_model, knowledge_model, positions, pdf_out)
        generated_files["pdf"] = pdf_out

    # 4. Generate PPTX
    generate_pptx_flag = getattr(config, "GENERATE_PPTX", True)
    if generate_pptx_flag:
        pptx_out = output_dir / "workflow.pptx"
        generate_pptx(graph_model, knowledge_model, positions, pptx_out)
        generated_files["pptx"] = pptx_out

    execution_time = time.time() - start_time
    logger.info(
        f"Stage 7 completed successfully in {execution_time:.4f}s. "
        f"Generated outputs: {list(generated_files.keys())}"
    )

    return generated_files

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Usage: python stage7_presentation.py <graph_json_path> <knowledge_json_path> [output_dir]")
        sys.exit(1)
        
    g_path = Path(sys.argv[1])
    k_path = Path(sys.argv[2])
    o_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else OUTPUT_DIR
    
    try:
        results = run_stage7(g_path, k_path, o_dir)
        print("Success!")
        for key, val in results.items():
            print(f" - {key}: {val}")
    except Exception as e:
        print(f"Error executing Stage 7: {e}")
        sys.exit(1)
