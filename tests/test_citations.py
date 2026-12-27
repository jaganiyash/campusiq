"""Unit tests for citations, evidence indicators, and abstention detection."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.citations import (
    assess_evidence_level,
    build_citations,
    check_citation_support,
    detect_abstention,
    extract_cited_pages,
    has_minimum_retrieval_support,
)


def _sample_hits():
    return [
        {
            "chunk_id": "doc_p10_c1",
            "doc_id": "doc",
            "doc_name": "aicte_ug_cse_curriculum.pdf",
            "page_number": 10,
            "similarity": 0.72,
            "text": "The total credit requirement for the B.Tech CSE degree is 160 credits across 8 semesters.",
        },
        {
            "chunk_id": "doc_p12_c2",
            "doc_id": "doc",
            "doc_name": "aicte_ug_cse_curriculum.pdf",
            "page_number": 12,
            "similarity": 0.44,
            "text": "Students must complete a mandatory three-week Induction Program in the first year.",
        },
    ]


def test_build_citations_deduplicates_and_formats():
    hits = _sample_hits() + [_sample_hits()[0]]
    cits = build_citations(hits)
    assert len(cits) == 2
    assert cits[0].page_number == 10
    assert cits[0].rank == 1


def test_evidence_levels():
    strong_cits = build_citations(_sample_hits())
    ev_strong = assess_evidence_level(strong_cits)
    assert ev_strong["level"] == "Strong"
    assert ev_strong["is_calibrated_probability"] is False
    assert has_minimum_retrieval_support(strong_cits) is True

    mod_hits = [{**_sample_hits()[1], "similarity": 0.42}]
    ev_mod = assess_evidence_level(build_citations(mod_hits))
    assert ev_mod["level"] == "Moderate"

    weak_hits = [{**_sample_hits()[1], "similarity": 0.15}]
    weak_cits = build_citations(weak_hits)
    ev_weak = assess_evidence_level(weak_cits)
    assert ev_weak["level"] == "Insufficient"
    assert has_minimum_retrieval_support(weak_cits) is False


def test_extract_cited_pages_formats():
    text = "The program requires 160 credits (Page 10) and induction covers 3 weeks (pp. 12-13). See pages 4, 5."
    pages = extract_cited_pages(text)
    assert pages == [4, 5, 10, 12, 13]


def test_citation_support_flags_fabricated_pages():
    cits = build_citations(_sample_hits())
    good = check_citation_support("It requires 160 credits (Page 10).", cits)
    assert good["has_fabricated_page"] is False
    assert good["valid_cited_pages"] == [10]

    bad = check_citation_support("Tuition is Rs 2 lakh (Page 99).", cits)
    assert bad["has_fabricated_page"] is True
    assert bad["fabricated_pages"] == [99]


def test_detect_abstention():
    assert detect_abstention("I am sorry, that information could not be found in the uploaded document.") is True
    assert detect_abstention("The total credit requirement is 160 credits (Page 10).") is False


def test_extract_cited_pages_colon_and_pdf_label():
    text = (
        'Grading table says AA/A+ in **Source 1 | Document: aicte.pdf | Page: 20**, '
        '(PDF Page 15), and (SOURCE id="1" pdf_page="5").'
    )
    assert extract_cited_pages(text) == [5, 15, 20]


def test_printed_page_mapping_and_source_boundaries():
    from app.citations import format_context_for_prompt

    hits = [
        {
            "chunk_id": "doc_p15_c1",
            "doc_id": "doc",
            "doc_name": "aicte_ug_cse_curriculum.pdf",
            "page_number": 15,
            "printed_page": 12,
            "similarity": 0.75,
            "text": "Total credits proposed for four-year B.Tech is 163.",
        }
    ]
    cits = build_citations(hits)
    ctx = format_context_for_prompt(cits)
    assert '<SOURCE id="1" pdf_page="15" printed_page="12"' in ctx
    assert '</SOURCE id="1" pdf_page="15">' in ctx

    # Model cites printed page 12 -> transparently maps back to PDF page 15
    check = check_citation_support("It requires 163 credits (Page 12).", cits)
    assert check["has_fabricated_page"] is False
    assert check["mapped_printed_to_pdf"] == {"12": 15}
    assert check["valid_cited_pages"] == [15]

    # Model cites completely unrelated ToC page 168 -> still flagged as fabricated!
    fab = check_citation_support("Micro specializations are on Page 168.", cits)
    assert fab["has_fabricated_page"] is True
    assert fab["fabricated_pages"] == [168]

