"""Citation formatting, evidence strength indicators, and source comparison.

Every CampusIQ answer must show the exact document name, page number, and
supporting passage retrieved from the vector database. This module keeps
citation logic transparent and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Set

from app.config import (
    STRONG_EVIDENCE_THRESHOLD,
    MODERATE_EVIDENCE_THRESHOLD,
    MIN_RETRIEVAL_SCORE,
)

# Common English stopwords ignored when computing keyword support overlap.
_STOPWORDS: Set[str] = {
    "the", "and", "for", "that", "this", "with", "are", "was", "were", "from",
    "have", "has", "had", "not", "but", "you", "your", "can", "will", "into",
    "about", "which", "what", "when", "where", "who", "how", "why", "also",
    "their", "there", "been", "being", "than", "then", "them", "they", "such",
    "used", "using", "based", "only", "page", "document", "context", "answer",
    "could", "would", "should", "may", "might", "more", "most", "some", "each",
    "all", "any", "per", "one", "two", "three", "other", "over", "under",
}


@dataclass
class Citation:
    """Structured citation returned alongside every CampusIQ answer."""

    rank: int
    doc_id: str
    doc_name: str
    page_number: int
    chunk_id: str
    similarity: float
    excerpt: str
    full_text: str
    printed_page: Optional[int] = None

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def make_excerpt(text: str, max_chars: int = 360) -> str:
    """Create a readable excerpt without awkwardly cutting mid-word."""
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= max_chars:
        return compact
    truncated = compact[:max_chars].rsplit(" ", 1)[0]
    return f"{truncated}..."


def build_citations(retrieved_chunks: List[Dict[str, object]], max_excerpt_chars: int = 360) -> List[Citation]:
    """Convert raw vector-store retrieval dicts into clean Citation objects."""
    citations: List[Citation] = []
    seen_ids: Set[str] = set()

    for idx, item in enumerate(retrieved_chunks, start=1):
        chunk_id = str(item.get("chunk_id", f"chunk_{idx}"))
        if chunk_id in seen_ids:
            continue
        seen_ids.add(chunk_id)

        full_text = str(item.get("text", "")).strip()
        similarity = round(float(item.get("similarity", 0.0)), 4)

        raw_printed = item.get("printed_page")
        printed_page = int(raw_printed) if raw_printed and int(raw_printed) > 0 else None

        citations.append(
            Citation(
                rank=idx,
                doc_id=str(item.get("doc_id", "unknown")),
                doc_name=str(item.get("doc_name", "Unknown document")),
                page_number=int(item.get("page_number", 0)),
                printed_page=printed_page,
                chunk_id=chunk_id,
                similarity=similarity,
                excerpt=make_excerpt(full_text, max_excerpt_chars),
                full_text=full_text,
            )
        )

    return citations


def assess_evidence_level(citations: List[Citation]) -> Dict[str, object]:
    """Categorize document support as Strong, Moderate, or Insufficient.

    IMPORTANT: This is a transparent retrieval-similarity indicator, NOT a
    calibrated probability of factual correctness.
    """
    if not citations:
        return {
            "level": "Insufficient",
            "top_similarity": 0.0,
            "avg_similarity": 0.0,
            "reason": "No passages were retrieved from the uploaded document.",
            "is_calibrated_probability": False,
        }

    top_sim = max(c.similarity for c in citations)
    avg_sim = round(sum(c.similarity for c in citations) / len(citations), 4)

    if top_sim >= STRONG_EVIDENCE_THRESHOLD:
        level = "Strong"
        reason = (
            f"Top retrieved passage cosine similarity ({top_sim:.2f}) exceeds "
            f"the strong-evidence threshold ({STRONG_EVIDENCE_THRESHOLD:.2f})."
        )
    elif top_sim >= MODERATE_EVIDENCE_THRESHOLD:
        level = "Moderate"
        reason = (
            f"Top retrieved passage cosine similarity ({top_sim:.2f}) falls between "
            f"{MODERATE_EVIDENCE_THRESHOLD:.2f} and {STRONG_EVIDENCE_THRESHOLD:.2f}. "
            "Inspect the supporting passages carefully."
        )
    else:
        level = "Insufficient"
        reason = (
            f"Top retrieved passage cosine similarity ({top_sim:.2f}) is below "
            f"the minimum support threshold ({MODERATE_EVIDENCE_THRESHOLD:.2f}). "
            "The document may not answer this question."
        )

    return {
        "level": level,
        "top_similarity": round(top_sim, 4),
        "avg_similarity": avg_sim,
        "reason": reason,
        "is_calibrated_probability": False,
    }


def has_minimum_retrieval_support(citations: List[Citation]) -> bool:
    """Return True if at least one retrieved passage meets the minimum threshold."""
    if not citations:
        return False
    return max(c.similarity for c in citations) >= MIN_RETRIEVAL_SCORE


def format_context_for_prompt(citations: List[Citation]) -> str:
    """Format retrieved citations with explicit opening & closing boundary tags.

    Wrapping each chunk in matching `<SOURCE ...> ... </SOURCE>` tags prevents
    small LLMs (<4B) from bleeding facts across chunk boundaries and citing a
    neighboring chunk's page number. Both PDF page and printed footer page are
    shown explicitly when available.
    """
    if not citations:
        return "No relevant document passages found."

    blocks: List[str] = []
    for c in citations:
        printed_attr = f' printed_page="{c.printed_page}"' if c.printed_page else ""
        blocks.append(
            f'<SOURCE id="{c.rank}" pdf_page="{c.page_number}"{printed_attr} '
            f'document="{c.doc_name}" similarity="{c.similarity:.2f}">\n'
            f"{c.full_text}\n"
            f'</SOURCE id="{c.rank}" pdf_page="{c.page_number}">'
        )
    return "\n\n".join(blocks)


def extract_cited_pages(
    answer_text: str,
    citations: Optional[List[Citation]] = None,
) -> List[int]:
    """Extract numeric page citations referenced in an LLM answer.

    Handles forms such as:
    - "Page 12", "PDF Page 12", "Page: 20", "page #20", "p. 12", "pp. 12-13"
    - "Pages 4, 5", and "pdf_page=\"15\""
    - Optionally resolves "Source N" when a `citations` list is provided and no
      explicit page number was attached inside that same parenthetical/phrase.
    """
    pages: Set[int] = set()

    # Match explicit page labels including optional colon/hash/equals/quotes (e.g. "Page: 20", 'pdf_page="15"').
    page_pattern = re.compile(
        r"\b(?:pdf[_\s]+)?(?:pages?|pp?\.?)\s*[:#=]?[\s\"']*(\d+)(?:\s*[-–]\s*(\d+))?",
        re.IGNORECASE,
    )
    for match in page_pattern.finditer(answer_text):
        start = int(match.group(1))
        end_str = match.group(2)
        if 1 <= start <= 2000:
            pages.add(start)
        if end_str:
            end = int(end_str)
            if start <= end <= min(start + 10, 2000):
                for p in range(start, end + 1):
                    pages.add(p)

    # Match comma-separated page lists: "Pages 12, 13, 14"
    for match in re.finditer(r"\b(?:pdf\s+)?pages?\s*[:#]?\s*((?:\d+\s*,\s*)+\d+)", answer_text, re.IGNORECASE):
        for num in re.findall(r"\d+", match.group(1)):
            val = int(num)
            if 1 <= val <= 2000:
                pages.add(val)

    # If the model cited `Source N` without writing a page number, resolve via retrieved map.
    if citations:
        rank_to_page = {c.rank: c.page_number for c in citations}
        for match in re.finditer(r"\bSource\s+(\d+)\b", answer_text, re.IGNORECASE):
            # Look briefly ahead to avoid double-counting if "Page X" immediately follows.
            tail = answer_text[match.end():match.end() + 24]
            if not re.search(r"\b(?:pdf[_\s]+)?(?:pages?|pp?\.?)\s*[:#=]?\s*\d+", tail, re.IGNORECASE):
                rank = int(match.group(1))
                if rank in rank_to_page:
                    pages.add(rank_to_page[rank])

    return sorted(pages)


def check_citation_support(answer_text: str, citations: List[Citation]) -> Dict[str, object]:
    """Validate page citations against retrieved chunks, handling printed-to-PDF mapping.

    Also computes a lightweight lexical overlap ratio between substantive answer
    terms and the retrieved context to flag potential unsupported claims.
    """
    raw_cited_pages = extract_cited_pages(answer_text, citations=citations)
    retrieved_pages = sorted({c.page_number for c in citations})
    retrieved_set = set(retrieved_pages)

    # Build printed_page -> pdf_page map from retrieved sources only.
    printed_to_pdf: Dict[int, int] = {}
    for c in citations:
        if c.printed_page is not None and c.printed_page != c.page_number:
            printed_to_pdf[c.printed_page] = c.page_number

    valid_cited_pages: List[int] = []
    mapped_printed_to_pdf: Dict[str, int] = {}
    fabricated_pages: List[int] = []

    for p in raw_cited_pages:
        if p in retrieved_set:
            if p not in valid_cited_pages:
                valid_cited_pages.append(p)
        elif p in printed_to_pdf:
            pdf_p = printed_to_pdf[p]
            mapped_printed_to_pdf[str(p)] = pdf_p
            if pdf_p not in valid_cited_pages:
                valid_cited_pages.append(pdf_p)
        else:
            fabricated_pages.append(p)

    valid_cited_pages.sort()

    # Simple lexical grounding ratio (fraction of substantive answer words found in context).
    context_text = " ".join(c.full_text for c in citations).lower()
    context_words = set(re.findall(r"[a-z0-9]{3,}", context_text))
    answer_words = [
        w for w in re.findall(r"[a-z0-9]{3,}", answer_text.lower())
        if w not in _STOPWORDS
    ]
    if answer_words:
        supported_words = [w for w in answer_words if w in context_words]
        lexical_grounding = round(len(supported_words) / len(answer_words), 3)
    else:
        lexical_grounding = 0.0

    return {
        "cited_pages": valid_cited_pages if not fabricated_pages else sorted(set(valid_cited_pages + fabricated_pages)),
        "raw_cited_pages": raw_cited_pages,
        "mapped_printed_to_pdf": mapped_printed_to_pdf,
        "retrieved_pages": retrieved_pages,
        "valid_cited_pages": valid_cited_pages,
        "fabricated_pages": fabricated_pages,
        "has_fabricated_page": len(fabricated_pages) > 0,
        "lexical_grounding_ratio": lexical_grounding,
    }


def detect_abstention(answer_text: str) -> bool:
    """Detect whether the assistant explicitly declined to answer from the document."""
    lowered = answer_text.lower()
    abstention_phrases = (
        "could not be found",
        "not found in the",
        "not available in the",
        "does not contain",
        "not mentioned in the",
        "not present in the",
        "cannot find",
        "no information about",
        "not specified in the",
        "not covered in the",
        "not provided in the",
        "insufficient information",
        "retrieved passages are insufficient",
        "not stated in the",
        "not included in the",
        "unavailable in the uploaded",
    )
    return any(phrase in lowered for phrase in abstention_phrases)
