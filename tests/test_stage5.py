import json
import pytest
from pathlib import Path
from config import InvalidJSONError
from pipeline.stage5_mermaid import run_stage5

@pytest.fixture
def temp_dirs(tmp_path):
    input_dir = tmp_path / "inputs"
    output_dir = tmp_path / "outputs"
    input_dir.mkdir()
    output_dir.mkdir()
    return input_dir, output_dir

@pytest.fixture
def sample_graph_json(temp_dirs):
    input_dir, _ = temp_dirs
    graph_file = input_dir / "graph.json"
    
    # Notice we serialize using alias name "from"
    graph_data = {
      "nodes": [
        {"id": "S1", "label": "Start Process"},
        {"id": "S2", "label": "Decision Step"},
        {"id": "S3", "label": "Success Path"}
      ],
      "edges": [
        {"from": "S1", "to": "S2", "label": None},
        {"from": "S2", "to": "S3", "label": "Approved"}
      ]
    }
    
    with open(graph_file, "w", encoding="utf-8") as f:
        json.dump(graph_data, f)
    return graph_file

def test_stage5_success(sample_graph_json, temp_dirs):
    _, output_dir = temp_dirs
    output_file = run_stage5(sample_graph_json, output_dir=output_dir)
    
    assert output_file.name == "workflow.mmd"
    assert output_file.exists()

    with open(output_file, "r", encoding="utf-8") as f:
        mermaid_content = f.read()

    lines = [line.strip() for line in mermaid_content.splitlines() if line.strip()]

    # Verify header
    assert lines[0] == "flowchart TD"

    # Verify node declarations
    assert "S1[Start Process]" in lines
    assert "S2[Decision Step]" in lines
    assert "S3[Success Path]" in lines

    # Verify edge transitions
    assert "S1 --> S2" in lines
    assert "S2 -->|Approved| S3" in lines

def test_stage5_invalid_json(temp_dirs):
    input_dir, output_dir = temp_dirs
    graph_file = input_dir / "graph.json"
    with open(graph_file, "w", encoding="utf-8") as f:
        f.write("{invalid json}")

    with pytest.raises(InvalidJSONError):
        run_stage5(graph_file, output_dir=output_dir)
