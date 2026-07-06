import datetime
import json
import logging
import time
from pathlib import Path
from pydantic import ValidationError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

import config
from config import (
    OUTPUT_DIR,
    RETRY_COUNT,
    InvalidJSONError,
    APITimeoutError,
    APIRateLimitError,
    PipelineError,
)
from llm_client import LLMClient
from schemas import Workflow, WorkflowKnowledge

logger = logging.getLogger("pipeline.stage4_knowledge")

class KnowledgeGenerationError(PipelineError):
    """Raised when knowledge generation fails after retries."""
    pass

@retry(
    stop=stop_after_attempt(RETRY_COUNT),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((InvalidJSONError, APITimeoutError, APIRateLimitError)),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def generate_and_validate_knowledge(prompt_template: str, workflow_json_str: str, doc_content: str) -> WorkflowKnowledge:
    """
    Constructs the prompt, calls the LLM, and validates the output schema.
    Retries automatically using Tenacity if invalid JSON or API errors occur.
    """
    prompt = prompt_template.replace("{workflow_json}", workflow_json_str).replace("{document_markdown}", doc_content)
    
    logger.info("Sending LLM request for knowledge generation...")
    raw_response = LLMClient.generate(prompt)
    raw_response = raw_response.strip()

    # Strip <think>...</think> block if present
    if raw_response.startswith("<think>"):
        end_think = raw_response.find("</think>")
        if end_think != -1:
            raw_response = raw_response[end_think + 8:].strip()

    # Strip markdown code block wrappers if they exist
    if raw_response.startswith("```"):
        first_newline = raw_response.find("\n")
        if first_newline != -1:
            raw_response = raw_response[first_newline:].strip()
        if raw_response.endswith("```"):
            raw_response = raw_response[:-3].strip()

    try:
        parsed_json = json.loads(raw_response)
    except json.JSONDecodeError as je:
        logger.error(f"JSON parsing failed during knowledge extraction: {je}. Raw response: {raw_response}")
        raise InvalidJSONError(f"LLM output is not valid JSON: {je}")

    # Inject generated_at if not present or normalize it
    if "generated_at" not in parsed_json or not parsed_json["generated_at"]:
        parsed_json["generated_at"] = datetime.datetime.utcnow().isoformat() + "Z"

    try:
        knowledge_model = WorkflowKnowledge.model_validate(parsed_json)
        return knowledge_model
    except ValidationError as ve:
        logger.error(f"Pydantic validation failed for WorkflowKnowledge: {ve}")
        raise InvalidJSONError(f"JSON does not conform to WorkflowKnowledge schema: {ve}")

def run_stage4(workflow_json_path: Path, document_md_path: Path = None, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Runs Stage 4: Knowledge Generation.
    Reads workflow.json and document.md, calls the LLM to generate rich semantic details,
    validates the output, and writes outputs/workflow_knowledge.json.
    """
    start_time = time.time()
    logger.info(f"Stage 4 (Knowledge Generation) started for input: {workflow_json_path}")

    if not workflow_json_path.exists():
        logger.error(f"Input workflow JSON file not found: {workflow_json_path}")
        raise FileNotFoundError(f"Input file not found: {workflow_json_path}")

    if document_md_path is None:
        document_md_path = workflow_json_path.parent / "document.md"

    if not document_md_path.exists():
        logger.error(f"Context document markdown file not found: {document_md_path}")
        raise FileNotFoundError(f"Context file not found: {document_md_path}")

    # Read inputs
    with open(workflow_json_path, "r", encoding="utf-8") as f:
        workflow_json_str = f.read()

    with open(document_md_path, "r", encoding="utf-8") as f:
        doc_content = f.read()

    # Load prompt template
    prompt_template_path = Path(__file__).resolve().parent.parent / "prompts" / "knowledge_prompt.txt"
    if not prompt_template_path.exists():
        logger.error(f"Prompt template file not found: {prompt_template_path}")
        raise FileNotFoundError(f"Prompt template file not found: {prompt_template_path}")

    with open(prompt_template_path, "r", encoding="utf-8") as f:
        prompt_template = f.read()

    try:
        # Generate & validate knowledge
        knowledge_model = generate_and_validate_knowledge(prompt_template, workflow_json_str, doc_content)

        # Ensure directory exists and write file
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / "workflow_knowledge.json"

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(knowledge_model.model_dump_json(indent=2))

        file_size = output_file.stat().st_size
        execution_time = time.time() - start_time
        logger.info(
            f"Stage 4 completed in {execution_time:.4f}s. "
            f"Output file: {output_file} ({file_size} bytes)."
        )
        return output_file

    except InvalidJSONError as ije:
        logger.error(f"Stage 4 failed validation after all retry attempts: {ije}")
        raise KnowledgeGenerationError(f"Stage 4 execution failed: {ije}")
    except Exception as e:
        logger.error(f"Stage 4 encountered unexpected error: {e}")
        raise KnowledgeGenerationError(f"Stage 4 execution failed: {e}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Usage: python stage4_knowledge.py <workflow_json_path> <document_md_path>")
        sys.exit(1)
        
    w_path = Path(sys.argv[1])
    d_path = Path(sys.argv[2])
    try:
        out_path = run_stage4(w_path, d_path)
        print(f"Success! Output written to {out_path}")
    except Exception as e:
        print(f"Error executing Stage 4: {e}")
        sys.exit(1)
