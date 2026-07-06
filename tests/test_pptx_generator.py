import tempfile
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from schemas import Graph, GraphNode, GraphEdge, WorkflowKnowledge, StepKnowledge, NodePosition
from pipeline.presentation.pptx_generator import generate_pptx

def test_pptx_generation_slide_count_and_editable_shapes():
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
                summary="Summary description.",
                description="Long description details.",
                purpose="Purpose.",
                activities=["Activity 1"],
                possible_outcomes=["Outcome 1"],
                important_notes=["Note 1"],
                related_documents=["Doc 1"]
            )
        ]
    )
    positions = {
        "S1": NodePosition(id="S1", x=100.0, y=100.0, width=180.0, height=80.0)
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "workflow.pptx"
        generate_pptx(graph, knowledge, positions, out_path)
        
        # Verify file exists
        assert out_path.exists()
        
        # Parse generated presentation
        prs = Presentation(str(out_path))
        
        # Slide count matches step count (1) + 3 (title + overview + flowchart) = 4 slides
        assert len(prs.slides) == 4
        
        # Verify shapes are not rasterized images
        # Check Slide 4 (the flowchart slide)
        flowchart_slide = prs.slides[3]
        for shape in flowchart_slide.shapes:
            # All shapes should be auto shapes (rectangles, connectors, textboxes), not images
            assert shape.shape_type != MSO_SHAPE_TYPE.PICTURE
            
        # Verify text is editable and present
        title_slide = prs.slides[0]
        assert title_slide.shapes.title.text == "Test Workflow"
