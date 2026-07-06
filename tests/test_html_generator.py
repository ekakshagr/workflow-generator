import json
from pathlib import Path
import tempfile
from schemas import Graph, GraphNode, GraphEdge, WorkflowKnowledge, StepKnowledge, NodePosition
from pipeline.presentation.html_generator import generate_html

def test_html_generation_and_data_injection():
    # Setup mock inputs
    graph = Graph(
        nodes=[GraphNode(id="S1", label="Step 1")],
        edges=[]
    )
    knowledge = WorkflowKnowledge(
        workflow_name="Test Workflow",
        generated_at="2026-07-01T12:00:00Z",
        steps=[
            StepKnowledge(
                step_id="S1",
                title="Step 1",
                summary="Summary",
                description="Desc",
                purpose="Purpose",
                activities=["Act"],
                possible_outcomes=["Out"],
                important_notes=["Note"],
                related_documents=["Doc"]
            )
        ]
    )
    positions = {
        "S1": NodePosition(id="S1", x=100.0, y=100.0, width=180.0, height=80.0)
    }

    # Generate html into a temp file
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "workflow.html"
        generate_html(graph, knowledge, positions, out_path)
        
        # Verify file exists
        assert out_path.exists()
        
        # Verify it contains valid HTML
        content = out_path.read_text(encoding="utf-8")
        assert "<!DOCTYPE html>" in content
        assert "</html>" in content
        
        # Verify it has the script tag containing the injected payload
        assert 'id="workflow-data"' in content
        
        # Extract and parse injected payload
        marker = 'id="workflow-data" type="application/json">'
        parts = content.split(marker)
        assert len(parts) > 1
        json_content = parts[1].split('</script>')[0].strip()
        
        payload = json.loads(json_content)
        assert "graph" in payload
        assert "knowledge" in payload
        assert payload["knowledge"]["workflow_name"] == "Test Workflow"
        assert payload["graph"]["nodes"][0]["id"] == "S1"
        assert payload["graph"]["nodes"][0]["position"]["x"] == 100.0
