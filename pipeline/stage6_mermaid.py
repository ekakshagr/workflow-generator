import json
import logging
import time
from pathlib import Path
from pydantic import ValidationError

from config import OUTPUT_DIR, InvalidJSONError, PipelineError
from schemas import Graph

logger = logging.getLogger("pipeline.stage6")

def generate_mermaid_from_graph(graph: Graph) -> str:
    """
    Renders a Graph model into a standard Mermaid diagram representation.
    """
    lines = ["flowchart TD", ""]

    def clean(text: str) -> str:
        if not text:
            return ""
        # Remove parentheses and square brackets to prevent Mermaid syntax/parser errors
        text = text.replace("(", "").replace(")", "")
        text = text.replace("[", "").replace("]", "")
        # Replace double quotes with single quotes
        text = text.replace('"', "'")
        return text.strip()

    # Declare nodes: ID[Label]
    for node in graph.nodes:
        lines.append(f"{node.id}[{clean(node.label)}]")

    # Declare edges
    if graph.edges:
        lines.append("")  # Empty line separator between nodes and edges
        for edge in graph.edges:
            # We access from_node (aliased as 'from' in Pydantic)
            cleaned_label = clean(edge.label)
            if cleaned_label:
                lines.append(f"{edge.from_node} -->|{cleaned_label}| {edge.to}")
            else:
                lines.append(f"{edge.from_node} --> {edge.to}")

    # Ensure single trailing newline
    return "\n".join(lines) + "\n"

def run_stage6(input_file: Path, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Runs Stage 6 of the pipeline: Mermaid Diagram Generation.
    Reads graph.json, renders a deterministic Mermaid diagram, and outputs workflow.mmd.
    """
    start_time = time.time()
    logger.info(f"Stage 6 started for input: {input_file}")

    if not input_file.exists():
        logger.error(f"Input graph file not found: {input_file}")
        raise FileNotFoundError(f"Input file not found: {input_file}")

    # Read and parse graph JSON
    with open(input_file, "r", encoding="utf-8") as f:
        try:
            graph_data = json.load(f)
        except json.JSONDecodeError as je:
            logger.error(f"Failed to parse input as JSON: {je}")
            raise InvalidJSONError(f"Input is not valid JSON: {je}")

    # Validate input using Pydantic Graph schema
    try:
        graph_model = Graph.model_validate(graph_data)
    except ValidationError as ve:
        logger.error(f"Input graph validation failed: {ve}")
        raise InvalidJSONError(f"Graph JSON does not match Graph schema: {ve}")

    # Render Mermaid representation
    mermaid_content = generate_mermaid_from_graph(graph_model)

    # Write output to workflow.mmd
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "workflow.mmd"

    try:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(mermaid_content)
    except Exception as e:
        logger.error(f"Failed to write Mermaid output to {output_file}: {e}")
        raise PipelineError(f"Failed to save workflow.mmd: {e}")

    duration = time.time() - start_time
    logger.info(f"Stage 6 completed in {duration:.4f}s. Output file: {output_file}")
    
    return output_file

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python stage6_mermaid.py <graph_file_path>")
        sys.exit(1)
        
    input_path = Path(sys.argv[1])
    try:
        output_path = run_stage6(input_path)
        print(f"Success! Output written to {output_path}")
    except Exception as e:
        print(f"Error executing Stage 6: {e}")
        sys.exit(1)
