"""End-to-end local Retrieval-Augmented Generation (RAG) pipeline for CampusIQ.

Coordinates:
1. PDF ingestion and page-preserving chunking
2. Local embedding generation (Sentence Transformers)
3. Persistent ChromaDB vector storage
4. Similarity retrieval + evidence assessment + strict no-answer gating
5. Local Ollama LLM generation with mandatory page citations
6. Local JSONL logging for real analytics and user feedback
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from app.citations import (
    Citation,
    assess_evidence_level,
    build_citations,
    check_citation_support,
    detect_abstention,
    format_context_for_prompt,
    has_minimum_retrieval_support,
)
from app.config import (
    CHAT_LOG_PATH,
    CHROMA_PERSIST_DIR,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_COLLECTION_NAME,
    DEFAULT_TOP_K,
    DOC_REGISTRY_PATH,
    DOCUMENTS_DIR,
    SIMPLE_EXPLAIN_INSTRUCTION,
    SYSTEM_PROMPT,
    UPLOAD_DIR,
)
from app.document_processor import process_pdf
from app.embeddings import LocalEmbeddingService
from app.model_manager import OllamaManager, get_memory_snapshot
from app.vector_store import LocalVectorStore


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _make_doc_id(file_name: str, file_bytes: Optional[bytes] = None) -> str:
    """Create a deterministic, filesystem-safe document identifier."""
    stem = Path(file_name).stem.lower()
    safe_stem = "".join(ch if ch.isalnum() else "_" for ch in stem).strip("_")[:32]
    digest = hashlib.sha256(file_bytes or file_name.encode("utf-8")).hexdigest()[:8]
    return f"{safe_stem}_{digest}"


class CampusIQPipeline:
    """Main orchestrator class for document management and grounded QA."""

    def __init__(
        self,
        persist_dir: Path | str = CHROMA_PERSIST_DIR,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
        top_k: int = DEFAULT_TOP_K,
        log_path: Path | str = CHAT_LOG_PATH,
        registry_path: Path | str = DOC_REGISTRY_PATH,
        auto_load_default: bool = True,
    ) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.top_k = top_k
        self.log_path = Path(log_path)
        self.registry_path = Path(registry_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)

        self.embeddings = LocalEmbeddingService()
        self.vector_store = LocalVectorStore(
            persist_dir=persist_dir,
            collection_name=collection_name,
        )
        self.ollama = OllamaManager()

        if auto_load_default:
            self._ensure_default_document_indexed()

    # ------------------------------------------------------------------
    # Document Registry Helpers
    # ------------------------------------------------------------------
    def _load_registry(self) -> Dict[str, Dict[str, object]]:
        if not self.registry_path.exists():
            return {}
        try:
            with self.registry_path.open("r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return {}

    def _save_registry(self, registry: Dict[str, Dict[str, object]]) -> None:
        with self.registry_path.open("w", encoding="utf-8") as fh:
            json.dump(registry, fh, indent=2)

    def _ensure_default_document_indexed(self) -> None:
        """Auto-index the bundled AICTE PDF if no documents are currently stored."""
        registry = self._load_registry()
        if registry and self.vector_store.count() > 0:
            return

        default_pdf = DOCUMENTS_DIR / "aicte_ug_cse_curriculum.pdf"
        if default_pdf.exists():
            try:
                self.ingest_pdf(default_pdf, display_name=default_pdf.name, copy_to_uploads=False)
            except Exception:
                # Never crash server startup if auto-indexing hits a temporary issue.
                pass

    def list_documents(self) -> List[Dict[str, object]]:
        """Return metadata for all registered documents."""
        registry = self._load_registry()
        docs = list(registry.values())
        docs.sort(key=lambda d: str(d.get("uploaded_at", "")), reverse=True)
        return docs

    def ingest_pdf(
        self,
        pdf_path: Path | str,
        display_name: Optional[str] = None,
        copy_to_uploads: bool = True,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> Dict[str, object]:
        """Extract, chunk, embed, and store a PDF document locally."""
        start_time = time.perf_counter()
        src_path = Path(pdf_path)
        name = display_name or src_path.name
        raw_bytes = src_path.read_bytes()
        doc_id = _make_doc_id(name, raw_bytes)

        stored_path = src_path
        if copy_to_uploads:
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            stored_path = UPLOAD_DIR / f"{doc_id}.pdf"
            if src_path.resolve() != stored_path.resolve():
                shutil.copy2(src_path, stored_path)

        c_size = chunk_size if chunk_size is not None else self.chunk_size
        c_overlap = chunk_overlap if chunk_overlap is not None else self.chunk_overlap

        # 1. Extract pages and split into overlapping token chunks.
        chunks, stats = process_pdf(
            pdf_path=stored_path,
            doc_id=doc_id,
            doc_name=name,
            chunk_size=c_size,
            chunk_overlap=c_overlap,
        )

        # 2. Remove old chunks for this doc_id (idempotent re-indexing).
        self.vector_store.delete_document(doc_id)

        # 3. Generate local embeddings and store in ChromaDB.
        vectors = self.embeddings.embed_texts([c.text for c in chunks])
        indexed_count = self.vector_store.add_chunks(chunks, vectors)

        elapsed_s = round(time.perf_counter() - start_time, 2)
        record: Dict[str, object] = {
            "doc_id": doc_id,
            "file_name": name,
            "file_path": str(stored_path),
            "file_size_mb": round(len(raw_bytes) / (1024 * 1024), 2),
            "total_pages": stats["total_pages"],
            "non_empty_pages": stats["non_empty_pages"],
            "empty_pages_count": len(stats["empty_pages"]),
            "failed_pages_count": len(stats["failed_pages"]),
            "num_chunks": indexed_count,
            "chunk_size": c_size,
            "chunk_overlap": c_overlap,
            "tokenizer": stats["tokenizer"],
            "status": "Ready",
            "ingestion_time_s": elapsed_s,
            "uploaded_at": _utc_now_iso(),
        }

        registry = self._load_registry()
        registry[doc_id] = record
        self._save_registry(registry)
        return record

    def remove_document(self, doc_id: str) -> Dict[str, object]:
        """Remove a document's chunks from ChromaDB and delete it from registry."""
        registry = self._load_registry()
        if doc_id not in registry:
            raise KeyError(f"Document '{doc_id}' not found.")

        info = registry.pop(doc_id)
        deleted_chunks = self.vector_store.delete_document(doc_id)
        self._save_registry(registry)

        # Delete uploaded copy inside UPLOAD_DIR (never delete bundled DOCUMENTS_DIR PDF).
        stored_path = Path(str(info.get("file_path", "")))
        try:
            if stored_path.exists() and UPLOAD_DIR.resolve() in stored_path.resolve().parents:
                stored_path.unlink()
        except Exception:
            pass

        return {
            "doc_id": doc_id,
            "file_name": info.get("file_name"),
            "deleted_chunks": deleted_chunks,
            "status": "Removed",
        }

    def rebuild_index(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> Dict[str, object]:
        """Reset ChromaDB and re-index every registered PDF."""
        start_time = time.perf_counter()
        if chunk_size is not None:
            self.chunk_size = chunk_size
        if chunk_overlap is not None:
            self.chunk_overlap = chunk_overlap

        registry = self._load_registry()
        docs_to_rebuild = list(registry.values())

        # If registry is empty, look for the bundled default PDF.
        if not docs_to_rebuild:
            default_pdf = DOCUMENTS_DIR / "aicte_ug_cse_curriculum.pdf"
            if default_pdf.exists():
                docs_to_rebuild = [
                    {
                        "file_path": str(default_pdf),
                        "file_name": default_pdf.name,
                    }
                ]

        self.vector_store.reset_collection()
        rebuilt: List[Dict[str, object]] = []
        errors: List[str] = []

        for doc in docs_to_rebuild:
            path = Path(str(doc.get("file_path", "")))
            name = str(doc.get("file_name", path.name))
            if not path.exists():
                errors.append(f"Missing file for '{name}': {path}")
                continue
            try:
                rec = self.ingest_pdf(
                    path,
                    display_name=name,
                    copy_to_uploads=False,
                    chunk_size=self.chunk_size,
                    chunk_overlap=self.chunk_overlap,
                )
                rebuilt.append(rec)
            except Exception as exc:
                errors.append(f"Failed to re-index '{name}': {exc}")

        return {
            "rebuilt_documents": len(rebuilt),
            "total_chunks": self.vector_store.count(),
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "duration_s": round(time.perf_counter() - start_time, 2),
            "errors": errors,
            "documents": rebuilt,
        }

    # ------------------------------------------------------------------
    # Retrieval & Grounded Question Answering
    # ------------------------------------------------------------------
    def retrieve(
        self,
        question: str,
        top_k: Optional[int] = None,
        doc_id: Optional[str] = None,
    ) -> tuple[List[Citation], float]:
        """Embed a query locally and retrieve top-k matching citations."""
        start_time = time.perf_counter()
        k = top_k if top_k is not None else self.top_k
        query_vec = self.embeddings.embed_query(question)
        raw_hits = self.vector_store.query(query_vec, top_k=k, doc_id=doc_id)
        citations = build_citations(raw_hits)
        retrieval_s = round(time.perf_counter() - start_time, 4)
        return citations, retrieval_s

    def answer_question(
        self,
        question: str,
        history: Optional[List[Dict[str, str]]] = None,
        top_k: Optional[int] = None,
        doc_id: Optional[str] = None,
        explain_simply: bool = False,
        log_interaction: bool = True,
        temperature: float = 0.1,
        max_tokens: int = 450,
    ) -> Dict[str, object]:
        """Run the full RAG pipeline and return an answer with verifiable citations."""
        total_start = time.perf_counter()
        cleaned_question = question.strip()
        if not cleaned_question:
            raise ValueError("Question cannot be empty.")

        query_id = str(uuid.uuid4())[:8]

        # Handle empty knowledge base gracefully.
        if self.vector_store.count() == 0:
            total_s = round(time.perf_counter() - total_start, 3)
            result = {
                "query_id": query_id,
                "question": cleaned_question,
                "answer": (
                    "No documents are currently indexed in CampusIQ. "
                    "Please upload a public academic PDF on the Document Library page first."
                ),
                "citations": [],
                "evidence": assess_evidence_level([]),
                "citation_check": check_citation_support("", []),
                "abstained": True,
                "explain_simply": explain_simply,
                "retrieval_latency_s": 0.0,
                "llm_latency_s": 0.0,
                "total_latency_s": total_s,
                "memory": get_memory_snapshot(),
                "model": self.ollama.model_name,
                "timestamp": _utc_now_iso(),
            }
            if log_interaction:
                self._append_log(result)
            return result

        # Step 1: Retrieve relevant passages locally.
        # If there is follow-up history and the question is very short, include a tiny
        # hint from the previous user message for better retrieval continuity.
        retrieval_query = cleaned_question
        if history and len(cleaned_question.split()) <= 7:
            prev_users = [m.get("content", "") for m in history if m.get("role") == "user"]
            if prev_users:
                retrieval_query = f"{prev_users[-1]} {cleaned_question}"

        citations, retrieval_s = self.retrieve(retrieval_query, top_k=top_k, doc_id=doc_id)
        evidence = assess_evidence_level(citations)

        # Step 2: Strict no-answer gate when retrieved evidence is clearly irrelevant.
        if not has_minimum_retrieval_support(citations):
            answer_text = (
                "I could not find relevant information to answer this question in the uploaded "
                f"document(s). The closest retrieved passage had a low similarity score "
                f"({evidence['top_similarity']:.2f}), so I am refusing to guess."
            )
            citation_check = check_citation_support(answer_text, citations)
            total_s = round(time.perf_counter() - total_start, 3)
            result = {
                "query_id": query_id,
                "question": cleaned_question,
                "answer": answer_text,
                "citations": [c.to_dict() for c in citations],
                "evidence": evidence,
                "citation_check": citation_check,
                "abstained": True,
                "explain_simply": explain_simply,
                "retrieval_latency_s": retrieval_s,
                "llm_latency_s": 0.0,
                "total_latency_s": total_s,
                "memory": get_memory_snapshot(),
                "model": self.ollama.model_name,
                "timestamp": _utc_now_iso(),
            }
            if log_interaction:
                self._append_log(result)
            return result

        # Step 3: Build grounded prompt with retrieved passages and optional history.
        system_content = SYSTEM_PROMPT + (SIMPLE_EXPLAIN_INSTRUCTION if explain_simply else "")
        context_block = format_context_for_prompt(citations)

        messages: List[Dict[str, str]] = [{"role": "system", "content": system_content}]
        if history:
            # Keep last 2 turns (4 messages) to respect the 8 GB RAM context budget.
            for msg in history[-4:]:
                role = msg.get("role", "")
                content = str(msg.get("content", "")).strip()
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content[:500]})

        user_prompt = (
            f"DOCUMENT CONTEXT:\n{context_block}\n\n"
            f"QUESTION: {cleaned_question}\n\n"
            "Instructions:\n"
            "- Answer using ONLY the text inside the matching <SOURCE>...</SOURCE> tags above.\n"
            "- For every important factual claim, cite the exact `pdf_page` attribute from the "
            "SAME <SOURCE> tag that contains that fact, written as `(PDF Page X)`.\n"
            "- NEVER copy page numbers printed inside a Table of Contents, footer, or text body.\n"
            "- NEVER attribute a fact from one <SOURCE> tag to a different <SOURCE> tag's page.\n"
            "- If the context does not contain the answer, clearly state that the "
            "information could not be found in the uploaded document."
        )
        messages.append({"role": "user", "content": user_prompt})

        # Step 4: Generate answer locally using Ollama (Qwen3 1.7B).
        llm_out = self.ollama.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        answer_text = str(llm_out["answer"])
        abstained = detect_abstention(answer_text)
        citation_check = check_citation_support(answer_text, citations)
        total_s = round(time.perf_counter() - total_start, 3)

        result = {
            "query_id": query_id,
            "question": cleaned_question,
            "answer": answer_text,
            "citations": [c.to_dict() for c in citations],
            "evidence": evidence,
            "citation_check": citation_check,
            "abstained": abstained,
            "explain_simply": explain_simply,
            "retrieval_latency_s": retrieval_s,
            "llm_latency_s": llm_out["llm_latency_s"],
            "total_latency_s": total_s,
            "prompt_eval_count": llm_out.get("prompt_eval_count", 0),
            "eval_count": llm_out.get("eval_count", 0),
            "memory": get_memory_snapshot(),
            "model": llm_out.get("model", self.ollama.model_name),
            "timestamp": _utc_now_iso(),
        }

        if log_interaction:
            self._append_log(result)
        return result

    # ------------------------------------------------------------------
    # Logging, Feedback & Live Analytics
    # ------------------------------------------------------------------
    def _append_log(self, result: Dict[str, object]) -> None:
        entry = {
            "query_id": result["query_id"],
            "timestamp": result["timestamp"],
            "question": result["question"],
            "answer_preview": str(result["answer"])[:240],
            "evidence_level": (result.get("evidence") or {}).get("level", "Unknown"),
            "top_similarity": (result.get("evidence") or {}).get("top_similarity", 0.0),
            "abstained": bool(result.get("abstained", False)),
            "has_fabricated_page": bool(
                (result.get("citation_check") or {}).get("has_fabricated_page", False)
            ),
            "lexical_grounding_ratio": (result.get("citation_check") or {}).get(
                "lexical_grounding_ratio", 0.0
            ),
            "retrieval_latency_s": result.get("retrieval_latency_s", 0.0),
            "llm_latency_s": result.get("llm_latency_s", 0.0),
            "total_latency_s": result.get("total_latency_s", 0.0),
            "app_rss_mb": (result.get("memory") or {}).get("app_rss_mb", 0.0),
            "ollama_rss_mb": (result.get("memory") or {}).get("ollama_rss_mb", 0.0),
            "model": result.get("model", self.ollama.model_name),
            "feedback": None,
        }
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")

    def read_logs(self) -> List[Dict[str, object]]:
        if not self.log_path.exists():
            return []
        entries: List[Dict[str, object]] = []
        with self.log_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return entries

    def record_feedback(self, query_id: str, rating: str) -> Dict[str, object]:
        """Update feedback ('helpful' or 'incorrect') for a logged interaction."""
        if rating not in ("helpful", "incorrect"):
            raise ValueError("Rating must be 'helpful' or 'incorrect'.")
        entries = self.read_logs()
        updated = False
        for entry in entries:
            if entry.get("query_id") == query_id:
                entry["feedback"] = rating
                updated = True
                break
        if not updated:
            return {"query_id": query_id, "rating": rating, "updated": False}

        with self.log_path.open("w", encoding="utf-8") as fh:
            for entry in entries:
                fh.write(json.dumps(entry) + "\n")
        return {"query_id": query_id, "rating": rating, "updated": True}

    def get_analytics(self) -> Dict[str, object]:
        """Compute live metrics strictly from actual logged queries and benchmarks."""
        logs = self.read_logs()
        total = len(logs)
        if total == 0:
            return {
                "total_questions": 0,
                "answered_questions": 0,
                "abstained_questions": 0,
                "avg_total_latency_s": 0.0,
                "avg_retrieval_latency_s": 0.0,
                "avg_llm_latency_s": 0.0,
                "avg_top_similarity": 0.0,
                "fabricated_page_rate_pct": 0.0,
                "helpful_count": 0,
                "incorrect_count": 0,
                "evidence_breakdown": {"Strong": 0, "Moderate": 0, "Insufficient": 0},
                "memory": get_memory_snapshot(),
                "recent_queries": [],
            }

        answered = sum(1 for x in logs if not x.get("abstained"))
        abstained = total - answered
        fabricated = sum(1 for x in logs if x.get("has_fabricated_page"))
        helpful = sum(1 for x in logs if x.get("feedback") == "helpful")
        incorrect = sum(1 for x in logs if x.get("feedback") == "incorrect")

        breakdown = {"Strong": 0, "Moderate": 0, "Insufficient": 0}
        for x in logs:
            lvl = str(x.get("evidence_level", "Insufficient"))
            if lvl in breakdown:
                breakdown[lvl] += 1

        return {
            "total_questions": total,
            "answered_questions": answered,
            "abstained_questions": abstained,
            "avg_total_latency_s": round(
                sum(float(x.get("total_latency_s", 0.0)) for x in logs) / total, 3
            ),
            "avg_retrieval_latency_s": round(
                sum(float(x.get("retrieval_latency_s", 0.0)) for x in logs) / total, 4
            ),
            "avg_llm_latency_s": round(
                sum(float(x.get("llm_latency_s", 0.0)) for x in logs) / total, 3
            ),
            "avg_top_similarity": round(
                sum(float(x.get("top_similarity", 0.0)) for x in logs) / total, 3
            ),
            "fabricated_page_rate_pct": round((fabricated / total) * 100.0, 1),
            "helpful_count": helpful,
            "incorrect_count": incorrect,
            "evidence_breakdown": breakdown,
            "memory": get_memory_snapshot(),
            "recent_queries": list(reversed(logs[-50:])),
        }
