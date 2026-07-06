import json
import logging
import time
from pathlib import Path
from pydantic import ValidationError

from config import OUTPUT_DIR, InvalidJSONError, PipelineError
from schemas import Workflow, Graph, GraphNode, GraphEdge

logger = logging.getLogger("pipeline.stage5")

def generate_graph_from_workflow(workflow: Workflow) -> Graph:
    """
    Deterministically transforms a Workflow model into a Graph model.
    Each workflow step becomes a GraphNode ("S{id}").
    Each step's next_step pointer becomes a GraphEdge.
    Any condition associated with the step becomes the edge label.
    """
    nodes = []
    edges = []

    for step in workflow.steps:
        # Create a node for every step
        node_id = f"S{step.id}"
        nodes.append(GraphNode(id=node_id, label=step.action))

        # Create edges if transitions or next_step exist
        if step.transitions:
            for transition in step.transitions:
                to_node_id = f"S{transition.next_step}"
                edge = GraphEdge(
                    **{
                        "from": node_id,
                        "to": to_node_id,
                        "label": transition.condition
                    }
                )
                edges.append(edge)
        elif step.next_step is not None:
            to_node_id = f"S{step.next_step}"
            edge = GraphEdge(
                **{
                    "from": node_id,
                    "to": to_node_id,
                    "label": step.condition
                }
            )
            edges.append(edge)

    # Construct the graph model
    try:
        graph_model = Graph(nodes=nodes, edges=edges)
        return graph_model
    except ValidationError as ve:
        logger.error(f"Failed to validate generated Graph schema: {ve}")
        raise InvalidJSONError(f"Generated Graph does not match schema: {ve}")

def run_stage5(input_file: Path, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Runs Stage 5 of the pipeline: Workflow Graph Generation.
    Reads workflow.json, constructs a deterministic graph model, and outputs graph.json.
    """
    start_time = time.time()
    logger.info(f"Stage 5 started for input: {input_file}")

    if not input_file.exists():
        logger.error(f"Input workflow file not found: {input_file}")
        raise FileNotFoundError(f"Input file not found: {input_file}")

    # Read and parse workflow JSON
    with open(input_file, "r", encoding="utf-8") as f:
        try:
            workflow_data = json.load(f)
        except json.JSONDecodeError as je:
            logger.error(f"Failed to parse input as JSON: {je}")
            raise InvalidJSONError(f"Input is not valid JSON: {je}")

    # Validate input using Pydantic Workflow schema
    try:
        workflow_model = Workflow.model_validate(workflow_data)
    except ValidationError as ve:
        logger.error(f"Input workflow validation failed: {ve}")
        raise InvalidJSONError(f"Workflow JSON does not match Workflow schema: {ve}")

    # Transform into Graph model
    graph_model = generate_graph_from_workflow(workflow_model)

    # Write output to graph.json
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "graph.json"
    
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            # Serialize using Pydantic's alias functionality so 'from_node' becomes 'from' in output JSON
            f.write(graph_model.model_dump_json(indent=2, by_alias=True))
    except Exception as e:
        logger.error(f"Failed to write graph output to {output_file}: {e}")
        raise PipelineError(f"Failed to save graph.json: {e}")

    duration = time.time() - start_time
    logger.info(f"Stage 5 completed in {duration:.4f}s. Output file: {output_file}")
    
    return output_file

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python stage5_graph.py <workflow_file_path>")
        sys.exit(1)
        
    input_path = Path(sys.argv[1])
    try:
        output_path = run_stage5(input_path)
        print(f"Success! Output written to {output_path}")
    except Exception as e:
        print(f"Error executing Stage 5: {e}")
        sys.exit(1)
