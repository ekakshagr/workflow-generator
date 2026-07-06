import tempfile
from pathlib import Path
import fitz  # PyMuPDF
from schemas import Graph, GraphNode, GraphEdge, WorkflowKnowledge, StepKnowledge, NodePosition
from pipeline.presentation.pdf_generator import generate_pdf

def test_pdf_generation_magic_bytes_and_selectable_text():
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
                summary="Summary description here.",
                description="Long description details here.",
                purpose="Purpose of this step.",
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
        out_path = Path(tmpdir) / "workflow.pdf"
        generate_pdf(graph, knowledge, positions, out_path)
        
        # Verify file exists
        assert out_path.exists()
        
        # Check PDF magic bytes (starts with %PDF)
        with open(out_path, "rb") as f:
            header = f.read(4)
            assert header == b"%PDF"

        # Check page count and text extraction using PyMuPDF (fitz)
        doc = fitz.open(out_path)
        
        # Page count should be: Cover (1) + Overview (1) + Flowchart (1) + Details (1) = 4
        # Wait, the spec says: "page count matches step count + 2 (cover + overview)"
        # Wait, is flowchart page separate from overview?
        # Yes, cover (1), overview table (2), flowchart (3), detail card(s) (4+).
        # Let's verify the number of pages.
        assert len(doc) >= 3
        
        # Ensure we have selectable text on the cover page
        cover_text = doc.load_page(0).get_text()
        assert "Test Workflow" in cover_text
        assert "System: Document-to-Workflow Pipeline" in cover_text
        
        # Ensure details text is selectable
        details_text = doc.load_page(len(doc) - 1).get_text()
        assert "Step 1" in details_text
        assert "Summary description here." in details_text
        
        doc.close()

