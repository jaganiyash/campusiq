"""Integration-style unit tests for the local RAG pipeline (using mocked LLM/embeddings)."""

from pathlib import Path
import sys

import fitz

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.rag_pipeline import CampusIQPipeline


class _DummyEmbeddings:
    model_name = "dummy-local-model"
    is_loaded = True

    def embed_texts(self, texts, batch_size=32):
        # Deterministic 4-dim toy embeddings keyed by domain keywords.
        vectors = []
        for t in texts:
            low = t.lower()
            v = [
                1.0 if "credit" in low else 0.05,
                1.0 if "database" in low or "sql" in low else 0.05,
                1.0 if "induction" in low else 0.05,
                0.1,
            ]
            norm = sum(x * x for x in v) ** 0.5
            vectors.append([x / norm for x in v])
        return vectors

    def embed_query(self, query):
        return self.embed_texts([query])[0]


class _DummyOllama:
    model_name = "qwen3:1.7b"

    def check_status(self):
        return {
            "ollama_running": True,
            "model_available": True,
            "target_model": self.model_name,
            "error": None,
        }

    def generate(self, messages, temperature=0.1, max_tokens=450, num_ctx=4096, disable_thinking=True):
        return {
            "answer": "The B.Tech CSE curriculum requires 160 credits (Page 1).",
            "model": self.model_name,
            "llm_latency_s": 0.12,
            "prompt_eval_count": 100,
            "eval_count": 15,
        }


def _make_pdf(path: Path) -> Path:
    doc = fitz.open()
    for text in [
        "Total credits required for B.Tech Computer Science is 160 credits.",
        "Database Management Systems covers SQL, normalization, and transactions.",
    ]:
        p = doc.new_page()
        p.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def test_pipeline_ingest_answer_feedback_and_remove(tmp_path: Path):
    pipe = CampusIQPipeline(
        persist_dir=tmp_path / "chroma",
        collection_name="test_col",
        log_path=tmp_path / "history.jsonl",
        registry_path=tmp_path / "registry.json",
        auto_load_default=False,
    )
    pipe.embeddings = _DummyEmbeddings()
    pipe.ollama = _DummyOllama()

    pdf_path = _make_pdf(tmp_path / "demo.pdf")
    rec = pipe.ingest_pdf(pdf_path, display_name="demo.pdf", copy_to_uploads=False)
    assert rec["total_pages"] == 2
    assert rec["num_chunks"] == 2

    res = pipe.answer_question("How many credits are required?", top_k=2)
    assert "160 credits" in res["answer"]
    assert res["citations"][0]["page_number"] == 1
    assert res["evidence"]["level"] == "Strong"
    assert res["citation_check"]["has_fabricated_page"] is False

    fb = pipe.record_feedback(res["query_id"], "helpful")
    assert fb["updated"] is True

    analytics = pipe.get_analytics()
    assert analytics["total_questions"] == 1
    assert analytics["helpful_count"] == 1

    removed = pipe.remove_document(rec["doc_id"])
    assert removed["deleted_chunks"] == 2
    assert pipe.vector_store.count() == 0
