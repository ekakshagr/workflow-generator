import logging
import re
import time
from pathlib import Path

from config import OUTPUT_DIR, EmptyDocumentError

logger = logging.getLogger("pipeline.stage2")

def clean_ocr_artifacts(line: str) -> str:
    """Removes common OCR artifacts and border symbols from a line."""
    # Remove leading/trailing pipes or backslashes (often from scanned page margins)
    line = re.sub(r'^[|\\]\s*', '', line)
    line = re.sub(r'\s*[|\\]$', '', line)
    
    # Replace common misrecognized bullet symbols (like o, ▪, ¤, •, ■, *) with a standard bullet
    line = re.sub(r'^[o▪¤•■\*]\s+', '- ', line)
    
    # Remove lines that are just random stray symbols (e.g. "|", "~", "_", ".", "/")
    if re.match(r'^[|~_./\\-]{1,2}$', line.strip()):
        return ""
        
    return line.strip()

def run_stage2(input_file: Path, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Runs Stage 2 of the pipeline: Markdown Normalization.
    Reads raw_text.txt, normalizes content to markdown, and writes document.md.
    """
    start_time = time.time()
    logger.info(f"Stage 2 started for input: {input_file}")

    if not input_file.exists():
        logger.error(f"Input file does not exist: {input_file}")
        raise FileNotFoundError(f"Input file not found: {input_file}")

    with open(input_file, "r", encoding="utf-8") as f:
        content = f.read()

    if not content.strip():
        logger.error("Input raw text file is empty.")
        raise EmptyDocumentError("Input raw text file is empty.")

    lines = content.splitlines()
    normalized_lines = []
    
    for line in lines:
        cleaned = clean_ocr_artifacts(line)
        normalized_lines.append(cleaned)

    processed_lines = []
    for line in normalized_lines:
        if not line:
            processed_lines.append("")
            continue

        # Detect Heading 1: All CAPS, under 80 characters, no trailing sentence punctuation
        # Exclude lines that are just numbers (e.g. page numbers or steps)
        if line.isupper() and len(line) < 80 and not line.endswith(('.', '?', '!', ':', ',')) and not re.match(r'^\d+\.?$', line):
            processed_lines.append(f"# {line}")
            continue

        # Detect Heading 2 or Heading 3 based on numeric list/section patterns
        # e.g., "1.1 Sub-step", "Section 2: Validation" (single numbers like "1." are treated as lists)
        heading_match = re.match(r'^(\d+(?:\.\d+)+)\s+([A-Z].*)$', line)
        named_heading_match = re.match(r'^(Section|Chapter|Step|Stage)\s+\d+[:\s]+(.*)$', line, re.IGNORECASE)

        if (heading_match or named_heading_match) and len(line) < 80:
            if heading_match:
                prefix = heading_match.group(1)
                # Level is based on dotted hierarchy (e.g. "1.1" -> 2 elements -> Level 3: ###)
                level = len(prefix.strip(".").split(".")) + 1
                hashes = "#" * min(max(level, 2), 6)
                processed_lines.append(f"{hashes} {line}")
            else:
                processed_lines.append(f"## {line}")
            continue

        # Normalize bullet lists (ensure they start with "- ")
        if line.startswith("- ") or line.startswith("• "):
            content_part = line[2:].strip()
            processed_lines.append(f"- {content_part}")
            continue

        # Normalize numbered lists (ensure they match "1. ", "2. ", etc.)
        numbered_list_match = re.match(r'^(\d+)\s*[\.\)-]\s+(.*)$', line)
        if numbered_list_match:
            num = numbered_list_match.group(1)
            rest = numbered_list_match.group(2)
            processed_lines.append(f"{num}. {rest}")
            continue

        # Append standard text line
        processed_lines.append(line)

    # Reconstruct document while removing duplicate consecutive empty lines
    final_lines = []
    prev_was_empty = False
    
    for line in processed_lines:
        if line == "":
            if not prev_was_empty:
                final_lines.append("")
                prev_was_empty = True
        else:
            final_lines.append(line)
            prev_was_empty = False

    final_content = "\n".join(final_lines).strip()
    
    if final_content:
        final_content += "\n"
    else:
        raise EmptyDocumentError("Normalized markdown content is empty.")

    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "document.md"
    
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(final_content)
    except Exception as e:
        logger.error(f"Failed to write markdown output to {output_file}: {e}")
        raise

    duration = time.time() - start_time
    logger.info(f"Stage 2 completed in {duration:.4f}s. Output file: {output_file}")
    
    return output_file

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python stage2_markdown.py <raw_text_file_path>")
        sys.exit(1)
        
    input_path = Path(sys.argv[1])
    try:
        output_path = run_stage2(input_path)
        print(f"Success! Output written to {output_path}")
    except Exception as e:
        print(f"Error executing Stage 2: {e}")
        sys.exit(1)
