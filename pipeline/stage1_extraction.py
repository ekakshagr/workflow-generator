import logging
import time
from pathlib import Path
import fitz  # PyMuPDF
import docx
import easyocr

from config import (
    OUTPUT_DIR,
    UnsupportedFileError,
    InvalidFileError,
    CorruptedFileError,
    OCRError,
    EmptyDocumentError,
)

logger = logging.getLogger("pipeline.stage1")

def extract_text_from_pdf(pdf_path: Path) -> str:
    """
    Extracts text from a PDF. If selectable text is found, uses PyMuPDF (fitz).
    If no selectable text is found, converts pages to images and runs EasyOCR.
    """
    logger.info(f"Opening PDF file: {pdf_path}")
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        logger.error(f"Failed to open PDF {pdf_path}: {e}")
        raise CorruptedFileError(f"Failed to parse PDF file. It might be corrupted: {e}")

    if len(doc) == 0:
        raise EmptyDocumentError("The PDF contains no pages.")

    # Check if there is selectable text across the document
    has_selectable_text = False
    full_text_list = []
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text()
        full_text_list.append(text)
        if text.strip():
            has_selectable_text = True

    if has_selectable_text:
        logger.info("PDF contains selectable text. Using PyMuPDF (fitz) direct extraction.")
        # Join text from all pages
        combined_text = "\n\n".join(full_text_list).strip()
        if not combined_text:
            raise EmptyDocumentError("No selectable text could be extracted from the PDF.")
        return combined_text
    else:
        logger.info("PDF contains no selectable text. Converting pages to images and running EasyOCR.")
        return extract_text_from_scanned_pdf(doc)

def extract_text_from_scanned_pdf(doc: fitz.Document) -> str:
    """
    Converts PDF pages into image bytes and runs EasyOCR on each page.
    """
    try:
        reader = easyocr.Reader(["en"])
    except Exception as e:
        logger.error(f"Failed to initialize EasyOCR reader: {e}")
        raise OCRError(f"EasyOCR reader initialization failed: {e}")

    pages_text = []
    for page_num in range(len(doc)):
        logger.info(f"Running OCR on PDF page {page_num + 1}/{len(doc)}")
        try:
            page = doc.load_page(page_num)
            # Render page to high-quality image bytes (DPI=150)
            pix = page.get_pixmap(dpi=150)
            img_bytes = pix.tobytes("png")

            # Perform OCR on image bytes
            results = reader.readtext(img_bytes, paragraph=True)
            
            # Sort results primarily by top coordinate (vertical), then by left coordinate (horizontal)
            # bbox is formatted as: [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
            # x[0][0][1] is y1 (top-left y), x[0][0][0] is x1 (top-left x)
            sorted_results = sorted(results, key=lambda x: (x[0][0][1], x[0][0][0]))
            
            page_text = "\n\n".join([text for _, text in sorted_results])
            pages_text.append(page_text)
        except Exception as e:
            logger.error(f"OCR failed on page {page_num + 1}: {e}")
            raise OCRError(f"OCR failed on page {page_num + 1}: {e}")

    combined_text = "\n\n".join(pages_text).strip()
    if not combined_text:
        raise EmptyDocumentError("EasyOCR extracted no text from the scanned PDF.")
    return combined_text

def extract_text_from_image(image_path: Path) -> str:
    """
    Extracts text from PNG, JPG, JPEG images using EasyOCR.
    """
    logger.info(f"Extracting text from image: {image_path}")
    try:
        reader = easyocr.Reader(["en"])
        results = reader.readtext(str(image_path), paragraph=True)
    except Exception as e:
        logger.error(f"EasyOCR extraction failed for image {image_path}: {e}")
        raise OCRError(f"EasyOCR extraction failed: {e}")

    # Sort results by vertical coordinate first, then horizontal
    sorted_results = sorted(results, key=lambda x: (x[0][0][1], x[0][0][0]))
    combined_text = "\n\n".join([text for _, text in sorted_results]).strip()

    if not combined_text:
        raise EmptyDocumentError("The image contains no extractable text.")
    return combined_text

def extract_text_from_docx(docx_path: Path) -> str:
    """
    Extracts text from DOCX using python-docx directly (no OCR).
    Preserves reading order, headings, and lists.
    """
    logger.info(f"Extracting text from DOCX: {docx_path}")
    try:
        doc = docx.Document(str(docx_path))
    except Exception as e:
        logger.error(f"Failed to open DOCX {docx_path}: {e}")
        raise CorruptedFileError(f"Failed to parse DOCX file. It might be corrupted: {e}")

    lines = []
    list_counter = 0
    in_numbered_list = False

    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            # Add empty line to preserve paragraph spacing
            lines.append("")
            in_numbered_list = False
            continue

        style_name = p.style.name if p.style else ""
        
        # Check if the paragraph has a list or heading style to preserve it for Stage 2
        if "List Bullet" in style_name:
            lines.append(f"• {text}")
            in_numbered_list = False
        elif "List Number" in style_name:
            if not in_numbered_list:
                in_numbered_list = True
                list_counter = 1
            else:
                list_counter += 1
            lines.append(f"{list_counter}. {text}")
        else:
            # It's a standard text paragraph or heading. Just add it.
            # Heading formatting is normalized in Stage 2 based on formatting/layout clues.
            lines.append(text)
            in_numbered_list = False

    combined_text = "\n".join(lines).strip()
    if not combined_text:
        raise EmptyDocumentError("The DOCX contains no extractable text.")
    return combined_text

def run_stage1(input_file: Path, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Runs Stage 1 of the pipeline: Text Extraction.
    Saves the extracted text to output_dir / raw_text.txt.
    """
    start_time = time.time()
    logger.info(f"Stage 1 started for input: {input_file}")

    if not input_file.exists():
        logger.error(f"Input file does not exist: {input_file}")
        raise FileNotFoundError(f"Input file not found: {input_file}")

    suffix = input_file.suffix.lower()
    
    if suffix not in [".pdf", ".docx", ".png", ".jpg", ".jpeg"]:
        logger.error(f"Unsupported file format: {suffix}")
        raise UnsupportedFileError(f"Unsupported file format: {suffix}")

    # route by extension
    if suffix == ".pdf":
        text = extract_text_from_pdf(input_file)
    elif suffix == ".docx":
        text = extract_text_from_docx(input_file)
    else:  # image format
        text = extract_text_from_image(input_file)

    # Write output to raw_text.txt
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "raw_text.txt"
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(text)
    except Exception as e:
        logger.error(f"Failed to write output to {output_file}: {e}")
        raise InvalidFileError(f"Failed to write extracted text: {e}")

    execution_time = time.time() - start_time
    logger.info(f"Stage 1 completed in {execution_time:.4f}s. Output file: {output_file}")
    
    return output_file

if __name__ == "__main__":
    # Allow running the stage independently
    import sys
    if len(sys.argv) < 2:
        print("Usage: python stage1_extraction.py <input_file_path>")
        sys.exit(1)
        
    input_path = Path(sys.argv[1])
    try:
        output_path = run_stage1(input_path)
        print(f"Success! Output written to {output_path}")
    except Exception as e:
        print(f"Error executing Stage 1: {e}")
        sys.exit(1)
