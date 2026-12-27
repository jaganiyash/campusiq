"""Reproducible 25-question RAG evaluation runner for CampusIQ.

Runs the exact same 25 questions against a fresh isolated ChromaDB collection
for a given chunk size while holding every other parameter constant:
- Embedding model: all-MiniLM-L6-v2
- LLM: qwen3:1.7b (Ollama local, temperature=0.1, think=False)
- Chunk overlap: 100 tokens
- Top-K: 4

Example usage:
    python evaluation/run_evaluation.py --chunk-size 500 --label baseline
    python evaluation/run_evaluation.py --chunk-size 800 --label improved
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List

import pandas as pd

# Allow running directly as `python evaluation/run_evaluation.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.citations import detect_abstention
from app.config import DOCUMENTS_DIR, EVALUATION_DIR
from app.rag_pipeline import CampusIQPipeline


def grade_response(item: Dict[str, object], result: Dict[str, object]) -> Dict[str, object]:
    """Transparent, rule-based grading distinguishing four separate dimensions:
    1. Answer correctness (or abstention correctness for unanswerable questions)
    2. Retrieval relevance (did top-k contain an expected source page?)
    3. Citation correctness (valid cited pages, zero fabricated pages)
    4. Unsupported claim detection
    """
    answer = str(result.get("answer", ""))
    answer_lower = answer.lower()
    abstained = bool(result.get("abstained", False)) or detect_abstention(answer)

    citations = result.get("citations") or []
    retrieved_pages = sorted({int(c.get("page_number", 0)) for c in citations})
    citation_check = result.get("citation_check") or {}
    cited_pages = list(citation_check.get("cited_pages") or [])
    has_fabricated = bool(citation_check.get("has_fabricated_page", False))
    lexical_grounding = float(citation_check.get("lexical_grounding_ratio", 0.0))

    expected_pages = [int(p) for p in (item.get("expected_pages") or [])]
    answerable = bool(item.get("answerable", True))
    fact_groups: List[List[str]] = item.get("required_fact_groups") or []

    # 1. Unanswerable questions: correctness = proper abstention.
    if not answerable:
        is_correct = abstained
        retrieval_hit = None
        citation_valid = not has_fabricated
        has_unsupported = (not abstained) or has_fabricated
        fact_match_ratio = 1.0 if abstained else 0.0
        reason = (
            "Correctly abstained (no fabricated answer)."
            if abstained
            else "Failed to abstain on an unanswerable question (possible hallucination)."
        )
        return {
            "is_correct": is_correct,
            "fact_match_ratio": fact_match_ratio,
            "retrieval_hit": retrieval_hit,
            "citation_valid": citation_valid,
            "has_unsupported_claim": has_unsupported,
            "abstained": abstained,
            "retrieved_pages": retrieved_pages,
            "cited_pages": cited_pages,
            "has_fabricated_page": has_fabricated,
            "lexical_grounding_ratio": lexical_grounding,
            "grade_reason": reason,
        }

    # 2. Answerable questions: check retrieval, fact coverage, citations, grounding.
    retrieval_hit = any(p in retrieved_pages for p in expected_pages) if expected_pages else True

    matched_groups = 0
    missing_groups: List[str] = []
    for group in fact_groups:
        if any(str(opt).lower() in answer_lower for opt in group):
            matched_groups += 1
        else:
            missing_groups.append("/".join(str(x) for x in group))

    total_groups = len(fact_groups)
    fact_match_ratio = round(matched_groups / total_groups, 3) if total_groups else 1.0
    is_correct = (not abstained) and (fact_match_ratio >= 0.75)

    cited_expected = any(p in cited_pages for p in expected_pages) if expected_pages else True
    citation_valid = (len(cited_pages) > 0) and (not has_fabricated) and cited_expected

    # Conservative unsupported-claim heuristic:
    # - Fabricated page number not present in retrieved passages, OR
    # - Non-abstained answer with very low lexical overlap (<0.30) with retrieved text.
    has_unsupported = has_fabricated or ((not abstained) and lexical_grounding < 0.30)

    if abstained:
        reason = "Incorrectly abstained on an answerable question."
    elif is_correct and not missing_groups:
        reason = "All required facts matched."
    elif is_correct:
        reason = f"Mostly correct ({matched_groups}/{total_groups} groups). Missing: {missing_groups}"
    else:
        reason = f"Incomplete/wrong ({matched_groups}/{total_groups} groups). Missing: {missing_groups}"

    return {
        "is_correct": is_correct,
        "fact_match_ratio": fact_match_ratio,
        "retrieval_hit": retrieval_hit,
        "citation_valid": citation_valid,
        "has_unsupported_claim": has_unsupported,
        "abstained": abstained,
        "retrieved_pages": retrieved_pages,
        "cited_pages": cited_pages,
        "raw_cited_pages": list(citation_check.get("raw_cited_pages") or cited_pages),
        "mapped_printed_to_pdf": dict(citation_check.get("mapped_printed_to_pdf") or {}),
        "has_fabricated_page": has_fabricated,
        "lexical_grounding_ratio": lexical_grounding,
        "grade_reason": reason,
    }


def run_benchmark(
    chunk_size: int,
    chunk_overlap: int,
    top_k: int,
    label: str,
    pdf_path: Path,
    questions_path: Path,
) -> Dict[str, object]:
    """Run all 25 benchmark questions in an isolated temp vector store."""
    with questions_path.open("r", encoding="utf-8") as fh:
        questions = json.load(fh)

    print(f"\n=== CampusIQ Evaluation: '{label}' (chunk_size={chunk_size}, overlap={chunk_overlap}, top_k={top_k}) ===")
    print(f"PDF: {pdf_path.name} | Questions: {len(questions)}")

    with tempfile.TemporaryDirectory(prefix=f"campusiq_eval_{label}_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        pipeline = CampusIQPipeline(
            persist_dir=tmp_path / "chroma",
            collection_name=f"eval_{label}_{chunk_size}",
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            top_k=top_k,
            log_path=tmp_path / "eval_log.jsonl",
            registry_path=tmp_path / "eval_registry.json",
            auto_load_default=False,
        )

        # Verify Ollama connectivity before indexing.
        ollama_status = pipeline.ollama.check_status()
        if not ollama_status["ollama_running"] or not ollama_status["model_available"]:
            raise RuntimeError(f"Ollama check failed: {ollama_status['error']}")

        ingest_start = time.perf_counter()
        doc_rec = pipeline.ingest_pdf(pdf_path, display_name=pdf_path.name, copy_to_uploads=False)
        ingest_s = round(time.perf_counter() - ingest_start, 2)
        print(f"Indexed {doc_rec['total_pages']} pages -> {doc_rec['num_chunks']} chunks in {ingest_s}s")

        # Warm up Ollama once so cold-start load time doesn't skew Q1 latency unfairly.
        try:
            pipeline.ollama.generate(
                messages=[{"role": "user", "content": "Say ready."}],
                temperature=0.0,
                max_tokens=8,
            )
            print("Ollama model warmed up.")
        except Exception:
            pass

        rows: List[Dict[str, object]] = []
        for idx, item in enumerate(questions, start=1):
            qid = item["id"]
            print(f"[{idx:02d}/{len(questions)}] {qid} ({item['difficulty']}): {item['question'][:68]}...")
            res = pipeline.answer_question(
                question=item["question"],
                top_k=top_k,
                log_interaction=False,
                temperature=0.1,
                max_tokens=400,
            )
            grade = grade_response(item, res)
            mem = res.get("memory") or {}
            ev = res.get("evidence") or {}

            row = {
                "id": qid,
                "difficulty": item["difficulty"],
                "answerable": item["answerable"],
                "question": item["question"],
                "expected_answer": item["expected_answer"],
                "expected_pages": item["expected_pages"],
                "actual_answer": res["answer"],
                "evidence_level": ev.get("level", "Unknown"),
                "top_similarity": ev.get("top_similarity", 0.0),
                "retrieval_latency_s": res["retrieval_latency_s"],
                "llm_latency_s": res["llm_latency_s"],
                "total_latency_s": res["total_latency_s"],
                "app_rss_mb": mem.get("app_rss_mb", 0.0),
                "ollama_rss_mb": mem.get("ollama_rss_mb", 0.0),
                **grade,
            }
            rows.append(row)
            status_str = "PASS" if grade["is_correct"] else "FAIL"
            print(
                f"     -> {status_str} | ret_hit={grade['retrieval_hit']} | "
                f"cit_ok={grade['citation_valid']} | unsup={grade['has_unsupported_claim']} | "
                f"{res['total_latency_s']:.2f}s"
            )

    # Aggregate metrics cleanly.
    total_q = len(rows)
    answerable_rows = [r for r in rows if r["answerable"]]
    easy_rows = [r for r in rows if r["difficulty"] == "easy"]
    diff_rows = [r for r in rows if r["difficulty"] == "difficult"]
    unans_rows = [r for r in rows if not r["answerable"]]

    def _pct(num: int, den: int) -> float:
        return round((num / den) * 100.0, 1) if den else 0.0

    summary: Dict[str, object] = {
        "label": label,
        "model": pipeline.ollama.model_name,
        "embedding_model": pipeline.embeddings.model_name,
        "pdf_file": pdf_path.name,
        "total_pages": doc_rec["total_pages"],
        "num_chunks": doc_rec["num_chunks"],
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "top_k": top_k,
        "ingestion_time_s": ingest_s,
        "total_questions": total_q,
        "answer_accuracy_pct": _pct(sum(1 for r in rows if r["is_correct"]), total_q),
        "answerable_accuracy_pct": _pct(sum(1 for r in answerable_rows if r["is_correct"]), len(answerable_rows)),
        "easy_accuracy_pct": _pct(sum(1 for r in easy_rows if r["is_correct"]), len(easy_rows)),
        "difficult_accuracy_pct": _pct(sum(1 for r in diff_rows if r["is_correct"]), len(diff_rows)),
        "abstention_accuracy_pct": _pct(sum(1 for r in unans_rows if r["abstained"]), len(unans_rows)),
        "retrieval_hit_rate_pct": _pct(
            sum(1 for r in answerable_rows if r["retrieval_hit"]), len(answerable_rows)
        ),
        "citation_correctness_pct": _pct(
            sum(1 for r in answerable_rows if r["citation_valid"]), len(answerable_rows)
        ),
        "fabricated_page_count": sum(1 for r in rows if r["has_fabricated_page"]),
        "unsupported_claim_count": sum(1 for r in rows if r["has_unsupported_claim"]),
        "unsupported_claim_rate_pct": _pct(
            sum(1 for r in rows if r["has_unsupported_claim"]), total_q
        ),
        "avg_retrieval_latency_s": round(sum(float(r["retrieval_latency_s"]) for r in rows) / total_q, 4),
        "avg_llm_latency_s": round(sum(float(r["llm_latency_s"]) for r in rows) / total_q, 3),
        "avg_total_latency_s": round(sum(float(r["total_latency_s"]) for r in rows) / total_q, 3),
        "avg_app_rss_mb": round(sum(float(r["app_rss_mb"]) for r in rows) / total_q, 1),
        "avg_ollama_rss_mb": round(sum(float(r["ollama_rss_mb"]) for r in rows) / total_q, 1),
        "peak_app_rss_mb": round(max(float(r["app_rss_mb"]) for r in rows), 1),
        "peak_ollama_rss_mb": round(max(float(r["ollama_rss_mb"]) for r in rows), 1),
    }

    # Save JSON and CSV artifacts.
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    res_json_path = EVALUATION_DIR / f"{label}_results.json"
    res_csv_path = EVALUATION_DIR / f"{label}_results.csv"
    sum_json_path = EVALUATION_DIR / f"{label}_summary.json"

    with res_json_path.open("w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=2)
    with sum_json_path.open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    pd.DataFrame(rows).to_csv(res_csv_path, index=False)

    print("\n--- SUMMARY ---")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print(f"Saved: {res_csv_path.name}, {res_json_path.name}, {sum_json_path.name}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CampusIQ 25-question evaluation.")
    parser.add_argument("--chunk-size", type=int, default=500, help="Chunk size in tokens.")
    parser.add_argument("--chunk-overlap", type=int, default=100, help="Chunk overlap in tokens.")
    parser.add_argument("--top-k", type=int, default=4, help="Number of retrieved passages.")
    parser.add_argument("--label", type=str, default="baseline", help="Output filename prefix.")
    parser.add_argument(
        "--pdf",
        type=str,
        default=str(DOCUMENTS_DIR / "aicte_ug_cse_curriculum.pdf"),
        help="Path to PDF document.",
    )
    parser.add_argument(
        "--questions",
        type=str,
        default=str(EVALUATION_DIR / "questions.json"),
        help="Path to questions JSON.",
    )
    args = parser.parse_args()

    run_benchmark(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        top_k=args.top_k,
        label=args.label,
        pdf_path=Path(args.pdf),
        questions_path=Path(args.questions),
    )


if __name__ == "__main__":
    main()
