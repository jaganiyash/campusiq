"""Unit tests for PDF ingestion, text cleaning, and page-preserving chunking."""

from pathlib import Path
import sys

import fitz
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.document_processor import (
    clean_text,
    chunk_pages,
    extract_pages_from_pdf,
    process_pdf,
    PageText,
)


def _create_sample_pdf(path: Path, page_texts: list[str]) -> Path:
    doc = fitz.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def test_clean_text_normalizes_whitespace_and_hyphens():
    raw = "Artificial  Intel-\nligence\u00a0and   Data\r\n\r\n\r\nScience."
    cleaned = clean_text(raw)
    assert "Intelligence" in cleaned
    assert "  " not in cleaned
    assert "\r" not in cleaned


def test_extract_pages_preserves_numbers_and_skips_empty(tmp_path: Path):
    pdf_path = _create_sample_pdf(
        tmp_path / "sample.pdf",
        ["Page one introduces computer science.", "", "Page three covers algorithms."],
    )
    pages, stats = extract_pages_from_pdf(pdf_path)
    assert stats["total_pages"] == 3
    assert stats["empty_pages"] == [2]
    assert [p.page_number for p in pages] == [1, 3]
    assert "algorithms" in pages[1].text


def test_extract_invalid_extension_raises(tmp_path: Path):
    txt = tmp_path / "notes.txt"
    txt.write_text("not a pdf", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported file format"):
        extract_pages_from_pdf(txt)


def test_extract_empty_pdf_raises(tmp_path: Path):
    pdf_path = _create_sample_pdf(tmp_path / "blank.pdf", ["", "   "])
    with pytest.raises(ValueError, match="No readable text"):
        extract_pages_from_pdf(pdf_path)


def test_chunk_pages_preserves_metadata_and_overlap():
    long_text = " ".join(f"word{i}" for i in range(600))
    pages = [PageText(page_number=7, text=long_text, char_count=len(long_text))]
    chunks = chunk_pages(pages, doc_id="demo_1", doc_name="demo.pdf", chunk_size=200, chunk_overlap=50)
    assert len(chunks) >= 3
    assert all(c.page_number == 7 for c in chunks)
    assert all(c.doc_name == "demo.pdf" for c in chunks)
    assert chunks[0].chunk_id != chunks[1].chunk_id


def test_process_pdf_end_to_end(tmp_path: Path):
    pdf_path = _create_sample_pdf(
        tmp_path / "curriculum.pdf",
        ["B.Tech Computer Science requires 160 credits.", "Database Management Systems syllabus."],
    )
    chunks, stats = process_pdf(pdf_path, doc_id="curr_1", chunk_size=300, chunk_overlap=50)
    assert stats["total_pages"] == 2
    assert stats["num_chunks"] == len(chunks)
    assert len(chunks) >= 2


def test_detect_printed_page_number():
    from app.document_processor import detect_printed_page

    sample = "AICTE Model Curriculum\n12\nGENERAL COURSE STRUCTURE & THEME\nCredits table here."
    assert detect_printed_page(sample, pdf_page=15, total_pages=218) == 12
    assert detect_printed_page("No standalone number line here.", pdf_page=15, total_pages=218) is None

