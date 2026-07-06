import json
from pathlib import Path
import pytest
from pydantic import ValidationError

from schemas import Workflow, WorkflowKnowledge
from pipeline.stage4_knowledge import run_stage4, generate_and_validate_knowledge, KnowledgeGenerationError

MOCK_WORKFLOW = {
    "workflow_name": "Test Workflow",
    "steps": [
        {
            "id": 1,
            "action": "First Action",
            "actor": "Developer",
            "input": "Requirements",
            "output": "Code",
            "condition": None,
            "next_step": 2
        },
        {
            "id": 2,
            "action": "Second Action",
            "actor": "QA",
            "input": "Code",
            "output": "Report",
            "condition": None,
            "next_step": None
        }
    ]
}

MOCK_KNOWLEDGE_RESPONSE = {
    "workflow_name": "Test Workflow",
    "generated_at": "2026-07-01T12:00:00Z",
    "steps": [
        {
            "step_id": "S1",
            "title": "First Action",
            "summary": "Short summary of step 1.",
            "description": "Longer description explaining the development process.",
            "purpose": "Why this step exists.",
            "activities": ["Coding", "Reviewing"],
            "possible_outcomes": ["Success", "Bug found"],
            "important_notes": ["Must follow style guide"],
            "related_documents": ["spec.md"]
        },
        {
            "step_id": "S2",
            "title": "Second Action",
            "summary": "Short summary of step 2.",
            "description": "Longer description explaining QA testing.",
            "purpose": "Verify software quality.",
            "activities": ["Integration test", "Unit test"],
            "possible_outcomes": ["Pass", "Fail"],
            "important_notes": ["No critical failures allowed"],
            "related_documents": ["checklist.txt"]
        }
    ]
}

def test_knowledge_generation_success(mocker):
    # Mock LLMClient.generate
    mocker.patch("llm_client.LLMClient.generate", return_value=json.dumps(MOCK_KNOWLEDGE_RESPONSE))

    prompt_template = "Context: {document_markdown}\nReference: {workflow_json}"
    w_str = json.dumps(MOCK_WORKFLOW)
    doc_content = "This is a document content."

    result = generate_and_validate_knowledge(prompt_template, w_str, doc_content)
    
    assert isinstance(result, WorkflowKnowledge)
    assert result.workflow_name == "Test Workflow"
    assert len(result.steps) == 2
    assert result.steps[0].step_id == "S1"
    assert result.steps[0].title == "First Action"

def test_knowledge_generation_retry_on_malformed_json(mocker):
    # First call: malformed JSON. Second call: valid JSON.
    mock_generate = mocker.patch("llm_client.LLMClient.generate")
    mock_generate.side_effect = [
        "This is not JSON at all!",
        json.dumps(MOCK_KNOWLEDGE_RESPONSE)
    ]

    prompt_template = "{workflow_json} {document_markdown}"
    w_str = json.dumps(MOCK_WORKFLOW)
    doc_content = "Context"

    result = generate_and_validate_knowledge(prompt_template, w_str, doc_content)
    assert isinstance(result, WorkflowKnowledge)
    assert mock_generate.call_count == 2

def test_knowledge_generation_max_retries_failed(mocker):
    # Always return malformed JSON
    mocker.patch("llm_client.LLMClient.generate", return_value="Malformed JSON")

    prompt_template = "{workflow_json} {document_markdown}"
    w_str = json.dumps(MOCK_WORKFLOW)
    doc_content = "Context"

    with pytest.raises(Exception):
        generate_and_validate_knowledge(prompt_template, w_str, doc_content)

def test_empty_workflow(mocker):
    empty_knowledge = {
        "workflow_name": "Empty Workflow",
        "generated_at": "2026-07-01T12:00:00Z",
        "steps": []
    }
    mocker.patch("llm_client.LLMClient.generate", return_value=json.dumps(empty_knowledge))

    prompt_template = "{workflow_json} {document_markdown}"
    w_str = json.dumps({"workflow_name": "Empty", "steps": []})
    doc_content = "Context"

    result = generate_and_validate_knowledge(prompt_template, w_str, doc_content)
    assert len(result.steps) == 0

def test_knowledge_generation_think_block(mocker):
    think_response = "<think>\nThinking about knowledge extraction...\n</think>\n" + json.dumps(MOCK_KNOWLEDGE_RESPONSE)
    mocker.patch("llm_client.LLMClient.generate", return_value=think_response)

    prompt_template = "Context: {document_markdown}\nReference: {workflow_json}"
    w_str = json.dumps(MOCK_WORKFLOW)
    doc_content = "This is a document content."

    result = generate_and_validate_knowledge(prompt_template, w_str, doc_content)
    
    assert isinstance(result, WorkflowKnowledge)
    assert result.workflow_name == "Test Workflow"
    assert len(result.steps) == 2
    assert result.steps[0].step_id == "S1"

