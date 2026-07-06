import pytest
from pathlib import Path
from config import EmptyDocumentError
from pipeline.stage2_markdown import run_stage2

@pytest.fixture
def temp_dirs(tmp_path):
    input_dir = tmp_path / "inputs"
    output_dir = tmp_path / "outputs"
    input_dir.mkdir()
    output_dir.mkdir()
    return input_dir, output_dir

def test_stage2_empty_file_error(temp_dirs):
    input_dir, output_dir = temp_dirs
    raw_file = input_dir / "raw_text.txt"
    with open(raw_file, "w", encoding="utf-8") as f:
        f.write("   \n   \n")

    with pytest.raises(EmptyDocumentError):
        run_stage2(raw_file, output_dir=output_dir)

def test_stage2_markdown_normalization(temp_dirs):
    input_dir, output_dir = temp_dirs
    raw_file = input_dir / "raw_text.txt"
    
    raw_content = """
| MAIN PIPELINE PROCESS
\\ 

1.1 Introduction
This is the first paragraph.
It spans multiple lines.


\\ ~

• Item A
o Item B
* Item C

1) Validate input
2. Process input
3- Export results

|  Stray artifact line  |
~
_
    """
    
    with open(raw_file, "w", encoding="utf-8") as f:
        f.write(raw_content)

    output_file = run_stage2(raw_file, output_dir=output_dir)
    assert output_file.name == "document.md"
    assert output_file.exists()

    with open(output_file, "r", encoding="utf-8") as f:
        normalized_content = f.read()

    lines = normalized_content.splitlines()

    # Checking headings
    assert "# MAIN PIPELINE PROCESS" in lines
    assert "### 1.1 Introduction" in lines

    # Checking spacing (no multiple consecutive empty lines)
    empty_indices = [i for i, line in enumerate(lines) if line == ""]
    # Check that there are no consecutive empty lines
    for idx in range(len(empty_indices) - 1):
        assert empty_indices[idx + 1] != empty_indices[idx] + 1

    # Checking bullet list normalization
    assert "- Item A" in lines
    assert "- Item B" in lines
    assert "- Item C" in lines

    # Checking numbered list normalization
    assert "1. Validate input" in lines
    assert "2. Process input" in lines
    assert "3. Export results" in lines

    # Checking OCR artifact removals
    assert "\\" not in lines
    assert "~" not in lines
    assert "_" not in lines
    assert "Stray artifact line" in lines  # Border pipes stripped, text remains
