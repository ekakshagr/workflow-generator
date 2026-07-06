import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from config import InvalidJSONError, APIRateLimitError, PipelineError
from pipeline.stage3_workflow import run_stage3

@pytest.fixture
def temp_dirs(tmp_path):
    input_dir = tmp_path / "inputs"
    output_dir = tmp_path / "outputs"
    input_dir.mkdir()
    output_dir.mkdir()
    return input_dir, output_dir

@pytest.fixture
def sample_markdown(temp_dirs):
    input_dir, _ = temp_dirs
    md_file = input_dir / "document.md"
    md_content = """# Sample Workflow
1. Introduction: Receive Request from Client.
2. Process: Validate Request details. Next step is 3.
3. Finish: Process complete.
"""
    with open(md_file, "w", encoding="utf-8") as f:
        f.write(md_content)
    return md_file

# Valid JSON matching schema
VALID_RESPONSE = """{
  "workflow_name": "Client Request Processing",
  "steps": [
    {
      "id": 1,
      "action": "Receive Request",
      "actor": "Client",
      "input": "Request form",
      "output": "Raw request data",
      "condition": null,
      "next_step": 2
    },
    {
      "id": 2,
      "action": "Validate Request",
      "actor": "System",
      "input": "Raw request data",
      "output": "Validated request",
      "condition": null,
      "next_step": null
    }
  ]
}"""

INVALID_JSON_RESPONSE = "This is not a JSON string, it's just text."

MISSING_FIELDS_RESPONSE = """{
  "steps": []
}"""

@patch("pipeline.stage3_workflow.LLMClient.generate")
def test_stage3_success(mock_llm_generate, sample_markdown, temp_dirs):
    _, output_dir = temp_dirs
    mock_llm_generate.return_value = VALID_RESPONSE

    output_file = run_stage3(sample_markdown, output_dir=output_dir)
    assert output_file.name == "workflow.json"
    assert output_file.exists()

    with open(output_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["workflow_name"] == "Client Request Processing"
    assert len(data["steps"]) == 2
    assert data["steps"][0]["action"] == "Receive Request"
    assert data["steps"][0]["next_step"] == 2
    mock_llm_generate.assert_called_once()

@patch("pipeline.stage3_workflow.LLMClient.generate")
def test_stage3_retry_and_success(mock_llm_generate, sample_markdown, temp_dirs):
    _, output_dir = temp_dirs
    # 1st call: invalid json
    # 2nd call: valid json
    mock_llm_generate.side_effect = [INVALID_JSON_RESPONSE, VALID_RESPONSE]

    output_file = run_stage3(sample_markdown, output_dir=output_dir)
    assert output_file.exists()
    assert mock_llm_generate.call_count == 2

@patch("pipeline.stage3_workflow.LLMClient.generate")
def test_stage3_schema_mismatch_retry_and_success(mock_llm_generate, sample_markdown, temp_dirs):
    _, output_dir = temp_dirs
    # 1st call: missing workflow_name field
    # 2nd call: valid json
    mock_llm_generate.side_effect = [MISSING_FIELDS_RESPONSE, VALID_RESPONSE]

    output_file = run_stage3(sample_markdown, output_dir=output_dir)
    assert output_file.exists()
    assert mock_llm_generate.call_count == 2

@patch("pipeline.stage3_workflow.LLMClient.generate")
def test_stage3_rate_limit_retry_and_success(mock_llm_generate, sample_markdown, temp_dirs):
    _, output_dir = temp_dirs
    # 1st call: rate limit error
    # 2nd call: valid json
    mock_llm_generate.side_effect = [APIRateLimitError("Rate limit hit"), VALID_RESPONSE]

    output_file = run_stage3(sample_markdown, output_dir=output_dir)
    assert output_file.exists()
    assert mock_llm_generate.call_count == 2

@patch("pipeline.stage3_workflow.LLMClient.generate")
def test_stage3_hard_failure(mock_llm_generate, sample_markdown, temp_dirs):
    _, output_dir = temp_dirs
    # Always return invalid json
    mock_llm_generate.return_value = INVALID_JSON_RESPONSE

    with pytest.raises(InvalidJSONError):
        run_stage3(sample_markdown, output_dir=output_dir)

    # config.RETRY_COUNT is 3, so it should attempt 3 times
    assert mock_llm_generate.call_count == 3

@patch("pipeline.stage3_workflow.LLMClient.generate")
def test_stage3_think_block(mock_llm_generate, sample_markdown, temp_dirs):
    _, output_dir = temp_dirs
    think_response = "<think>\nThinking about client request...\n</think>\n" + VALID_RESPONSE
    mock_llm_generate.return_value = think_response

    output_file = run_stage3(sample_markdown, output_dir=output_dir)
    assert output_file.exists()

    with open(output_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["workflow_name"] == "Client Request Processing"
    assert len(data["steps"]) == 2

