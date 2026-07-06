import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from config import (
    UnsupportedFileError,
    CorruptedFileError,
    OCRError,
    EmptyDocumentError,
)
from pipeline.stage1_extraction import run_stage1

@pytest.fixture
def temp_output_dir(tmp_path):
    return tmp_path / "outputs"

def test_unsupported_file_format(temp_output_dir):
    input_file = Path("dummy.xyz")
    with patch.object(Path, "exists", return_value=True):
        with pytest.raises(UnsupportedFileError):
            run_stage1(input_file, output_dir=temp_output_dir)

def test_file_not_found(temp_output_dir):
    input_file = Path("non_existent.pdf")
    with pytest.raises(FileNotFoundError):
        run_stage1(input_file, output_dir=temp_output_dir)

@patch("pipeline.stage1_extraction.fitz.open")
def test_pdf_selectable_text_extraction(mock_fitz_open, temp_output_dir):
    # Setup mock document
    mock_doc = MagicMock()
    mock_doc.__len__.return_value = 2
    
    mock_page1 = MagicMock()
    mock_page1.get_text.return_value = "Page 1 selectable text content"
    
    mock_page2 = MagicMock()
    mock_page2.get_text.return_value = "Page 2 selectable text content"
    
    mock_doc.load_page.side_effect = [mock_page1, mock_page2]
    mock_doc.__iter__.return_value = [mock_page1, mock_page2]
    mock_fitz_open.return_value = mock_doc

    input_file = Path("selectable.pdf")
    with patch.object(Path, "exists", return_value=True):
        output_file = run_stage1(input_file, output_dir=temp_output_dir)
        
    assert output_file.name == "raw_text.txt"
    assert output_file.exists()
    
    with open(output_file, "r", encoding="utf-8") as f:
        content = f.read()
    
    assert "Page 1 selectable text content" in content
    assert "Page 2 selectable text content" in content

@patch("pipeline.stage1_extraction.easyocr.Reader")
@patch("pipeline.stage1_extraction.fitz.open")
def test_pdf_scanned_ocr_fallback(mock_fitz_open, mock_easyocr_reader, temp_output_dir):
    # Mock fitz document representing scanned PDF
    mock_doc = MagicMock()
    mock_doc.__len__.return_value = 1
    
    mock_page = MagicMock()
    mock_page.get_text.return_value = "   "  # No selectable text
    mock_pix = MagicMock()
    mock_pix.tobytes.return_value = b"fake_png_bytes"
    mock_page.get_pixmap.return_value = mock_pix
    
    mock_doc.load_page.return_value = mock_page
    mock_doc.__iter__.return_value = [mock_page]
    mock_fitz_open.return_value = mock_doc

    # Mock EasyOCR
    mock_reader_instance = MagicMock()
    # EasyOCR paragraph mode returns list of (bbox, text)
    mock_reader_instance.readtext.return_value = [
        ([[0, 0], [100, 0], [100, 20], [0, 20]], "Extracted via OCR on scanned PDF")
    ]
    mock_easyocr_reader.return_value = mock_reader_instance

    input_file = Path("scanned.pdf")
    with patch.object(Path, "exists", return_value=True):
        output_file = run_stage1(input_file, output_dir=temp_output_dir)
        
    assert output_file.exists()
    with open(output_file, "r", encoding="utf-8") as f:
        content = f.read()
    
    assert "Extracted via OCR on scanned PDF" in content
    mock_reader_instance.readtext.assert_called_once_with(b"fake_png_bytes", paragraph=True)

@patch("pipeline.stage1_extraction.easyocr.Reader")
def test_image_ocr_extraction(mock_easyocr_reader, temp_output_dir):
    # Mock EasyOCR
    mock_reader_instance = MagicMock()
    mock_reader_instance.readtext.return_value = [
        ([[0, 0], [100, 0], [100, 20], [0, 20]], "Text from image OCR")
    ]
    mock_easyocr_reader.return_value = mock_reader_instance

    input_file = Path("photo.jpg")
    with patch.object(Path, "exists", return_value=True):
        output_file = run_stage1(input_file, output_dir=temp_output_dir)
        
    assert output_file.exists()
    with open(output_file, "r", encoding="utf-8") as f:
        content = f.read()
    
    assert "Text from image OCR" in content

@patch("pipeline.stage1_extraction.docx.Document")
def test_docx_text_extraction(mock_docx, temp_output_dir):
    # Setup mock DOCX paragraphs
    mock_p1 = MagicMock()
    mock_p1.text = "Heading text"
    mock_p1.style.name = "Heading 1"

    mock_p2 = MagicMock()
    mock_p2.text = "Bullet item A"
    mock_p2.style.name = "List Bullet"

    mock_p3 = MagicMock()
    mock_p3.text = "Numbered item 1"
    mock_p3.style.name = "List Number"

    mock_p4 = MagicMock()
    mock_p4.text = "Numbered item 2"
    mock_p4.style.name = "List Number"

    mock_doc = MagicMock()
    mock_doc.paragraphs = [mock_p1, mock_p2, mock_p3, mock_p4]
    mock_docx.return_value = mock_doc

    input_file = Path("doc.docx")
    with patch.object(Path, "exists", return_value=True):
        output_file = run_stage1(input_file, output_dir=temp_output_dir)
        
    assert output_file.exists()
    with open(output_file, "r", encoding="utf-8") as f:
        content = f.read()
        
    assert "Heading text" in content
    assert "• Bullet item A" in content
    assert "1. Numbered item 1" in content
    assert "2. Numbered item 2" in content

@patch("pipeline.stage1_extraction.fitz.open", side_effect=Exception("Corrupted PDF"))
def test_corrupted_pdf_error(mock_fitz_open, temp_output_dir):
    input_file = Path("corrupted.pdf")
    with patch.object(Path, "exists", return_value=True):
        with pytest.raises(CorruptedFileError):
            run_stage1(input_file, output_dir=temp_output_dir)

@patch("pipeline.stage1_extraction.fitz.open")
def test_empty_pdf_error(mock_fitz_open, temp_output_dir):
    mock_doc = MagicMock()
    mock_doc.__len__.return_value = 0
    mock_fitz_open.return_value = mock_doc

    input_file = Path("empty.pdf")
    with patch.object(Path, "exists", return_value=True):
        with pytest.raises(EmptyDocumentError):
            run_stage1(input_file, output_dir=temp_output_dir)
