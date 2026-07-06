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

from config import (
    OUTPUT_DIR,
    RETRY_COUNT,
    InvalidJSONError,
    APITimeoutError,
    APIRateLimitError,
    PipelineError,
)
from llm_client import LLMClient
from schemas import Workflow

logger = logging.getLogger("pipeline.stage3")

@retry(
    stop=stop_after_attempt(RETRY_COUNT),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((InvalidJSONError, APITimeoutError, APIRateLimitError)),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def generate_and_validate_workflow(prompt_template: str, document_content: str) -> Workflow:
    """
    Sends the document to the LLM and validates the JSON output using Pydantic.
    Retries automatically using Tenacity if JSON is invalid or API errors occur.
    """
    prompt = f"{prompt_template}\n\nDocument Content:\n{document_content}\n"
    
    # Trigger LLM generation
    raw_response = LLMClient.generate(prompt)
    raw_response = raw_response.strip()

    # Strip <think>...</think> block if present
    if raw_response.startswith("<think>"):
        end_think = raw_response.find("</think>")
        if end_think != -1:
            raw_response = raw_response[end_think + 8:].strip()

    # Strip code block decorators if present in the LLM response
    if raw_response.startswith("```"):
        # Strip the opening ```json or ```
        first_newline = raw_response.find("\n")
        if first_newline != -1:
            raw_response = raw_response[first_newline:].strip()
        if raw_response.endswith("```"):
            raw_response = raw_response[:-3].strip()

    try:
        parsed_json = json.loads(raw_response)
    except json.JSONDecodeError as je:
        logger.error(f"JSON parsing failed: {je}. Raw response: {raw_response}")
        raise InvalidJSONError(f"LLM output is not valid JSON: {je}")

    try:
        # Schema validation via Pydantic
        workflow_model = Workflow.model_validate(parsed_json)
        return workflow_model
    except ValidationError as ve:
        logger.error(f"Pydantic schema validation failed: {ve}")
        raise InvalidJSONError(f"JSON does not conform to Workflow schema: {ve}")

def run_stage3(input_file: Path, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Runs Stage 3 of the pipeline: Workflow JSON Extraction.
    Reads document.md, extracts workflow steps, and outputs workflow.json.
    """
    start_time = time.time()
    logger.info(f"Stage 3 started for input: {input_file}")

    if not input_file.exists():
        logger.error(f"Input markdown file not found: {input_file}")
        raise FileNotFoundError(f"Input file not found: {input_file}")

    with open(input_file, "r", encoding="utf-8") as f:
        doc_content = f.read()

    if not doc_content.strip():
        logger.error("Input document is empty.")
        raise PipelineError("Input document is empty.")

    # Read system prompt template
    prompt_template_path = Path(__file__).resolve().parent.parent / "prompts" / "stage3_prompt.txt"
    if not prompt_template_path.exists():
        logger.error(f"Prompt template file not found at: {prompt_template_path}")
        raise FileNotFoundError(f"Prompt template file not found at: {prompt_template_path}")

    with open(prompt_template_path, "r", encoding="utf-8") as f:
        prompt_template = f.read()

    try:
        # Generate & validate
        workflow_model = generate_and_validate_workflow(prompt_template, doc_content)

        # Write output to workflow.json
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / "workflow.json"
        
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(workflow_model.model_dump_json(indent=2))

        duration = time.time() - start_time
        logger.info(f"Stage 3 completed in {duration:.4f}s. Output file: {output_file}")
        return output_file

    except InvalidJSONError as ije:
        logger.error(f"Stage 3 failed validation after all retry attempts: {ije}")
        raise
    except Exception as e:
        logger.error(f"Stage 3 encountered unexpected error: {e}")
        raise PipelineError(f"Stage 3 execution failed: {e}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python stage3_workflow.py <markdown_file_path>")
        sys.exit(1)
        
    input_path = Path(sys.argv[1])
    try:
        output_path = run_stage3(input_path)
        print(f"Success! Output written to {output_path}")
    except Exception as e:
        print(f"Error executing Stage 3: {e}")
        sys.exit(1)
