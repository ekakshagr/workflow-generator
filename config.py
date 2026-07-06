import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = BASE_DIR / "outputs"

# Create output directory if it doesn't exist
DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# API Configurations
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_BASE_URL = os.getenv("GROQ_API_BASE_URL", "https://api.groq.com/openai/v1")

# Model Configuration
# Preferred models (in order):
# 1. qwen/qwen3-32b (Default)
# 2. meta-llama/llama-3.3-70b-versatile
# 3. meta-llama/llama-3.1-8b-instant
MODEL_NAME = os.getenv("MODEL_NAME", "qwen/qwen3-32b")

# Retry Configurations (for Tenacity & LLM validation failures)
RETRY_COUNT = int(os.getenv("RETRY_COUNT", "3"))

# File and Directory Configurations
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(DEFAULT_OUTPUT_DIR)))

# Knowledge generation configurations
KNOWLEDGE_MODEL = os.getenv("KNOWLEDGE_MODEL", "qwen/qwen3-32b")
KNOWLEDGE_MAX_TOKENS = int(os.getenv("KNOWLEDGE_MAX_TOKENS", "4096"))

# Presentation configurations
FRONTEND_DIR = BASE_DIR / "frontend"
FRONTEND_BUILD_DIR = FRONTEND_DIR / "dist"
LAYOUT_ENGINE = os.getenv("LAYOUT_ENGINE", "dagre")

# Output format toggles
GENERATE_HTML = os.getenv("GENERATE_HTML", "True").lower() == "true"
GENERATE_PDF = os.getenv("GENERATE_PDF", "True").lower() == "true"
GENERATE_PPTX = os.getenv("GENERATE_PPTX", "True").lower() == "true"


# Logging Configurations
LOG_LEVEL_STR = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_LEVEL = getattr(logging, LOG_LEVEL_STR, logging.INFO)

logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(BASE_DIR / "pipeline.log", encoding="utf-8")
    ]
)

# Custom Exceptions for clean error handling across the pipeline
class PipelineError(Exception):
    """Base exception for the Document-to-Workflow Pipeline."""
    pass

class UnsupportedFileError(PipelineError):
    """Raised when the input file format is not supported."""
    pass

class InvalidFileError(PipelineError):
    """Raised when the document file is invalid or cannot be parsed."""
    pass

class CorruptedFileError(PipelineError):
    """Raised when the document file is corrupted."""
    pass

class OCRError(PipelineError):
    """Raised when the OCR extraction fails."""
    pass

class EmptyDocumentError(PipelineError):
    """Raised when the document contains no extractable text."""
    pass

class InvalidJSONError(PipelineError):
    """Raised when the JSON payload or schema validation fails."""
    pass

class APITimeoutError(PipelineError):
    """Raised when the Groq API call times out."""
    pass

class APIRateLimitError(PipelineError):
    """Raised when the Groq API rate limit is exceeded."""
    pass

class APIError(PipelineError):
    """Raised when the Groq API returns a general error."""
    pass
