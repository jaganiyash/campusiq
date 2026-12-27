"""PDF ingestion and token-aware chunking with page-number preservation.

Uses PyMuPDF (`fitz`) to extract text page by page from academic PDFs,
normalizes whitespace, skips unreadable/empty pages safely, and splits text
into overlapping token chunks using `tiktoken` (falling back to word-count
splitting if tiktoken cannot load its encoding offline).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pymupdf as fitz  # PyMuPDF

# Try to load tiktoken for accurate token-based chunking.
# Note: tiktoken caches its encoding file after first download; if completely
# offline before caching, we gracefully fall back to a word-based approximation.
try:
    import tiktoken

    _ENCODING = tiktoken.get_encoding("cl100k_base")
except Exception:
    _ENCODING = None


@dataclass
class PageText:
    """Represents cleaned text extracted from a single PDF page."""

    page_number: int  # 1-indexed human-readable PDF page number
    text: str
    char_count: int
    printed_page: Optional[int] = None  # Footer/header page number printed inside the document


@dataclass
class TextChunk:
    """Represents a single chunk stored in ChromaDB with full provenance."""

    chunk_id: str
    doc_id: str
    doc_name: str
    page_number: int
    chunk_index: int
    text: str
    token_count: int
    printed_page: Optional[int] = None

    def to_metadata(self) -> Dict[str, object]:
        """Convert chunk metadata to a ChromaDB-compatible flat dict."""
        return {
            "doc_id": self.doc_id,
            "doc_name": self.doc_name,
            "page_number": int(self.page_number),
            "printed_page": int(self.printed_page) if self.printed_page is not None else 0,
            "chunk_index": int(self.chunk_index),
            "token_count": int(self.token_count),
        }

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def detect_printed_page(cleaned_text: str, pdf_page: int, total_pages: int) -> Optional[int]:
    """Detect a document's printed header/footer page number if unambiguously present.

    Many academic PDFs have cover/preface pages so printed page numbering differs
    from 1-indexed PDF page numbering (e.g., AICTE PDF page 15 is printed page 12).
    Checks the top 3 and bottom 2 non-empty lines for a standalone integer within a
    plausible offset from `pdf_page`.
    """
    lines = [line.strip() for line in cleaned_text.split("\n") if line.strip()]
    if not lines:
        return None

    candidates = lines[:3] + lines[-2:]
    for line in candidates:
        if re.fullmatch(r"\d{1,4}", line):
            num = int(line)
            if 1 <= num <= max(total_pages + 5, 1) and abs(num - pdf_page) <= 25:
                return num
    return None


def clean_text(raw_text: str) -> str:
    """Normalize whitespace and fix common PDF extraction artifacts.

    - Converts non-breaking spaces and control characters.
    - Joins hyphenated line breaks (e.g. "algo-\\nrithm" -> "algorithm").
    - Collapses repeated spaces/tabs while preserving paragraph breaks.
    """
    if not raw_text:
        return ""

    text = raw_text.replace("\u00a0", " ").replace("\r\n", "\n").replace("\r", "\n")
    # Remove null bytes or stray control characters (except newline/tab).
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    # Fix words broken across lines with a hyphen.
    text = re.sub(r"([A-Za-z])-\n([A-Za-z])", r"\1\2", text)
    # Collapse horizontal whitespace on each line.
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # Drop excessive blank lines (keep at most one blank line between paragraphs).
    cleaned_lines: List[str] = []
    blank_streak = 0
    for line in lines:
        if not line:
            blank_streak += 1
            if blank_streak <= 1:
                cleaned_lines.append("")
        else:
            blank_streak = 0
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()


def count_tokens(text: str) -> int:
    """Count tokens using cl100k_base (or a ~1.3x word approximation offline)."""
    if not text:
        return 0
    if _ENCODING is not None:
        return len(_ENCODING.encode(text))
    return max(1, int(round(len(text.split()) * 1.3)))


def _split_text_by_tokens(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> List[Tuple[str, int]]:
    """Split a single page's text into overlapping chunks.

    Returns a list of (chunk_text, token_count) tuples.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size.")

    cleaned = text.strip()
    if not cleaned:
        return []

    if _ENCODING is not None:
        tokens = _ENCODING.encode(cleaned)
        total = len(tokens)
        if total <= chunk_size:
            return [(cleaned, total)]

        step = chunk_size - chunk_overlap
        chunks: List[Tuple[str, int]] = []
        start = 0
        while start < total:
            end = min(start + chunk_size, total)
            chunk_str = _ENCODING.decode(tokens[start:end]).strip()
            if chunk_str:
                chunks.append((chunk_str, end - start))
            if end == total:
                break
            start += step
        return chunks

    # Offline fallback: word-based windowing approximating tokens.
    words = cleaned.split()
    approx_words = max(1, int(chunk_size / 1.3))
    approx_overlap = max(0, int(chunk_overlap / 1.3))
    step = max(1, approx_words - approx_overlap)

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + approx_words, len(words))
        chunk_str = " ".join(words[start:end]).strip()
        if chunk_str:
            chunks.append((chunk_str, count_tokens(chunk_str)))
        if end == len(words):
            break
        start += step
    return chunks


def extract_pages_from_pdf(pdf_path: Path | str) -> Tuple[List[PageText], Dict[str, object]]:
    """Extract cleaned text page by page from a PDF file.

    Returns:
        pages: List of PageText objects for non-empty pages.
        stats: Extraction report including total_pages, empty_pages, failed_pages,
               and total_characters.
    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is not a valid/readable PDF or contains no text.
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Unsupported file format '{path.suffix}'. Please upload a PDF file.")

    try:
        doc = fitz.open(str(path))
    except Exception as exc:
        raise ValueError(f"Could not open PDF '{path.name}': {exc}") from exc

    pages: List[PageText] = []
    empty_pages: List[int] = []
    failed_pages: List[int] = []
    total_chars = 0

    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError(f"PDF '{path.name}' contains zero pages.")

        if doc.needs_pass:
            raise ValueError(f"PDF '{path.name}' is password-protected and cannot be processed.")

        for index in range(total_pages):
            page_num = index + 1  # Convert 0-indexed to 1-indexed page number.
            try:
                raw_text = doc[index].get_text("text")
            except Exception:
                failed_pages.append(page_num)
                continue

            cleaned = clean_text(raw_text)
            if not cleaned:
                empty_pages.append(page_num)
                continue

            char_len = len(cleaned)
            total_chars += char_len
            printed_num = detect_printed_page(cleaned, page_num, total_pages)
            pages.append(
                PageText(
                    page_number=page_num,
                    text=cleaned,
                    char_count=char_len,
                    printed_page=printed_num,
                )
            )
    finally:
        doc.close()

    if not pages:
        raise ValueError(
            f"No readable text could be extracted from '{path.name}'. "
            "It may be a scanned image-only PDF or empty document."
        )

    stats: Dict[str, object] = {
        "total_pages": total_pages,
        "non_empty_pages": len(pages),
        "empty_pages": empty_pages,
        "failed_pages": failed_pages,
        "total_characters": total_chars,
        "tokenizer": "tiktoken:cl100k_base" if _ENCODING is not None else "word-approx",
    }
    return pages, stats


def chunk_pages(
    pages: List[PageText],
    doc_id: str,
    doc_name: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> List[TextChunk]:
    """Chunk extracted PDF pages while strictly preserving each chunk's page number.

    Each chunk originates from a single page so every page citation points
    precisely to the page that contains that excerpt.
    """
    chunks: List[TextChunk] = []
    global_index = 0

    for page in pages:
        split_items = _split_text_by_tokens(page.text, chunk_size, chunk_overlap)
        for chunk_text, token_len in split_items:
            chunk_id = f"{doc_id}_p{page.page_number}_c{global_index}"
            chunks.append(
                TextChunk(
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    doc_name=doc_name,
                    page_number=page.page_number,
                    chunk_index=global_index,
                    text=chunk_text,
                    token_count=token_len,
                    printed_page=page.printed_page,
                )
            )
            global_index += 1

    return chunks


def process_pdf(
    pdf_path: Path | str,
    doc_id: str,
    doc_name: Optional[str] = None,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> Tuple[List[TextChunk], Dict[str, object]]:
    """Convenience wrapper: extract text from PDF and split into chunks."""
    path = Path(pdf_path)
    display_name = doc_name or path.name
    pages, stats = extract_pages_from_pdf(path)
    chunks = chunk_pages(
        pages=pages,
        doc_id=doc_id,
        doc_name=display_name,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    stats["num_chunks"] = len(chunks)
    stats["chunk_size"] = chunk_size
    stats["chunk_overlap"] = chunk_overlap
    return chunks, stats
