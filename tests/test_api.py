import json
import pytest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

from config import (
    UnsupportedFileError,
    EmptyDocumentError,
    InvalidJSONError,
    APIRateLimitError,
)
from main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

@patch("main.run_stage1")
def test_stage1_endpoint(mock_run_stage1, tmp_path):
    # Mock stage 1 output
    dummy_txt = tmp_path / "raw_text.txt"
    with open(dummy_txt, "w", encoding="utf-8") as f:
        f.write("Raw extracted text content")
    mock_run_stage1.return_value = dummy_txt

    files = {"file": ("test.pdf", b"fake PDF bytes", "application/pdf")}
    response = client.post("/stage1", files=files)
    
    assert response.status_code == 200
    assert response.text == "Raw extracted text content"
    mock_run_stage1.assert_called_once()

@patch("main.run_stage1")
def test_stage1_unsupported_file_error(mock_run_stage1):
    mock_run_stage1.side_effect = UnsupportedFileError("Invalid format")

    files = {"file": ("test.txt", b"fake txt bytes", "text/plain")}
    response = client.post("/stage1", files=files)
    
    assert response.status_code == 400
    assert response.json()["error"] == "UnsupportedFileError"
    assert "Invalid format" in response.json()["message"]

@patch("main.run_stage2")
def test_stage2_empty_document_error(mock_run_stage2, tmp_path):
    mock_run_stage2.side_effect = EmptyDocumentError("Empty text document")

    files = {"file": ("raw_text.txt", b"", "text/plain")}
    response = client.post("/stage2", files=files)
    
    assert response.status_code == 422
    assert response.json()["error"] == "EmptyDocumentError"

@patch("main.run_stage3")
def test_stage3_invalid_json_error(mock_run_stage3):
    mock_run_stage3.side_effect = InvalidJSONError("Validation failed")

    files = {"file": ("document.md", b"# Markdown", "text/markdown")}
    response = client.post("/stage3", files=files)
    
    assert response.status_code == 422
    assert response.json()["error"] == "InvalidJSONError"

@patch("main.run_stage3")
def test_stage3_rate_limit_error(mock_run_stage3):
    mock_run_stage3.side_effect = APIRateLimitError("Too many requests")

    files = {"file": ("document.md", b"# Markdown", "text/markdown")}
    response = client.post("/stage3", files=files)
    
    assert response.status_code == 429
    assert response.json()["error"] == "APIRateLimitError"

@patch("main.run_stage7")
@patch("main.run_stage5")
@patch("main.run_stage4")
@patch("main.run_stage4_knowledge")
@patch("main.run_stage3")
@patch("main.run_stage2")
@patch("main.run_stage1")
def test_process_end_to_end(
    mock_run_stage1,
    mock_run_stage2,
    mock_run_stage3,
    mock_run_stage4_knowledge,
    mock_run_stage4,
    mock_run_stage5,
    mock_run_stage7,
    tmp_path
):
    # Mocking files for all stages
    f1 = tmp_path / "raw_text.txt"
    f2 = tmp_path / "document.md"
    f3 = tmp_path / "workflow.json"
    f4 = tmp_path / "workflow_knowledge.json"
    f5 = tmp_path / "graph.json"
    f6 = tmp_path / "workflow.mmd"

    # Stage 3 mock content
    workflow_data = {
        "workflow_name": "Fulfillment Process",
        "steps": [
            {"id": 1, "action": "Start", "actor": "User", "input": None, "output": None, "condition": None, "next_step": None}
        ]
    }
    with open(f3, "w", encoding="utf-8") as f:
        json.dump(workflow_data, f)

    # Stage 4 Knowledge mock content
    knowledge_data = {
        "workflow_name": "Fulfillment Process",
        "steps": [
            {
                "step_id": "S1",
                "title": "Start",
                "summary": "Start workflow",
                "description": "Initialize document",
                "purpose": "Ingestion",
                "activities": ["Ingest file"],
                "possible_outcomes": ["Success"],
                "important_notes": [],
                "related_documents": []
            }
        ]
    }
    with open(f4, "w", encoding="utf-8") as f:
        json.dump(knowledge_data, f)

    # Stage 4 Graph mock content
    graph_data = {
        "nodes": [{"id": "S1", "label": "Start"}],
        "edges": []
    }
    with open(f5, "w", encoding="utf-8") as f:
        json.dump(graph_data, f)

    # Stage 5 mock content
    with open(f6, "w", encoding="utf-8") as f:
        f.write("flowchart TD\nS1[Start]")

    mock_run_stage1.return_value = f1
    mock_run_stage2.return_value = f2
    mock_run_stage3.return_value = f3
    mock_run_stage4_knowledge.return_value = f4
    mock_run_stage4.return_value = f5
    mock_run_stage5.return_value = f6
    mock_run_stage7.return_value = {
        "html": tmp_path / "workflow.html",
        "pdf": tmp_path / "workflow.pdf",
        "pptx": tmp_path / "workflow.pptx"
    }

    files = {"file": ("order.pdf", b"fake PDF", "application/pdf")}
    response = client.post("/process", files=files)

    assert response.status_code == 200
    res_json = response.json()
    assert res_json["workflow_name"] == "Fulfillment Process"
    assert res_json["workflow"] == workflow_data
    # Verify graph structure matches, ignoring computed position keys
    res_nodes = [{k: v for k, v in n.items() if k != "position"} for n in res_json["graph"]["nodes"]]
    assert {"nodes": res_nodes, "edges": res_json["graph"]["edges"]} == graph_data
    assert res_json["knowledge"] == knowledge_data
    assert "flowchart TD" in res_json["mermaid"]


@patch("main.Path.exists")
def test_root_route_fallback(mock_exists):
    mock_exists.return_value = False
    response = client.get("/")
    assert response.status_code == 200
    assert "Frontend Not Built" in response.text


