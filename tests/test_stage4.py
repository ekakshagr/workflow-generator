import json
import pytest
from pathlib import Path
from config import InvalidJSONError
from pipeline.stage4_graph import run_stage4

@pytest.fixture
def temp_dirs(tmp_path):
    input_dir = tmp_path / "inputs"
    output_dir = tmp_path / "outputs"
    input_dir.mkdir()
    output_dir.mkdir()
    return input_dir, output_dir

@pytest.fixture
def sample_workflow_json(temp_dirs):
    input_dir, _ = temp_dirs
    workflow_file = input_dir / "workflow.json"
    
    workflow_data = {
      "workflow_name": "Sample Order Process",
      "steps": [
        {
          "id": 1,
          "action": "Place Order",
          "actor": "Customer",
          "input": "Cart items",
          "output": "Order request",
          "condition": None,
          "next_step": 2
        },
        {
          "id": 2,
          "action": "Process Payment",
          "actor": "Billing System",
          "input": "Order request",
          "output": "Receipt",
          "condition": "Payment Successful",
          "next_step": 3
        },
        {
          "id": 3,
          "action": "Fulfill Items",
          "actor": "Warehouse",
          "input": "Receipt",
          "output": "Shipment package",
          "condition": None,
          "next_step": None
        }
      ]
    }
    
    with open(workflow_file, "w", encoding="utf-8") as f:
        json.dump(workflow_data, f)
    return workflow_file

def test_stage4_success(sample_workflow_json, temp_dirs):
    _, output_dir = temp_dirs
    output_file = run_stage4(sample_workflow_json, output_dir=output_dir)
    
    assert output_file.name == "graph.json"
    assert output_file.exists()

    with open(output_file, "r", encoding="utf-8") as f:
        graph_data = json.load(f)

    # Check nodes
    nodes = graph_data["nodes"]
    assert len(nodes) == 3
    assert nodes[0]["id"] == "S1"
    assert nodes[0]["label"] == "Place Order"
    assert nodes[1]["id"] == "S2"
    assert nodes[1]["label"] == "Process Payment"
    assert nodes[2]["id"] == "S3"
    assert nodes[2]["label"] == "Fulfill Items"

    # Check edges
    edges = graph_data["edges"]
    assert len(edges) == 2
    
    # 1st Edge S1 -> S2 (no condition)
    assert edges[0]["from"] == "S1"
    assert edges[0]["to"] == "S2"
    assert edges[0]["label"] is None

    # 2nd Edge S2 -> S3 (conditional)
    assert edges[1]["from"] == "S2"
    assert edges[1]["to"] == "S3"
    assert edges[1]["label"] == "Payment Successful"

def test_stage4_invalid_json(temp_dirs):
    input_dir, output_dir = temp_dirs
    workflow_file = input_dir / "workflow.json"
    with open(workflow_file, "w", encoding="utf-8") as f:
        f.write("Not json.")

    with pytest.raises(InvalidJSONError):
        run_stage4(workflow_file, output_dir=output_dir)

def test_stage4_validation_failure(temp_dirs):
    input_dir, output_dir = temp_dirs
    workflow_file = input_dir / "workflow.json"
    # missing action
    bad_workflow = {
        "workflow_name": "Bad",
        "steps": [{"id": 1, "next_step": None}]
    }
    with open(workflow_file, "w", encoding="utf-8") as f:
        json.dump(bad_workflow, f)

    with pytest.raises(InvalidJSONError):
        run_stage4(workflow_file, output_dir=output_dir)
