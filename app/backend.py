"""FastAPI REST backend for CampusIQ.

Provides clean, typed endpoints for:
- Local health & Ollama status
- PDF upload, listing, removal, and index rebuilding
- Grounded RAG chat with citations & evidence indicators
- User feedback logging
- Real-time analytics & saved evaluation benchmarks
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import (
    BASE_DIR,
    EVALUATION_DIR,
    MODEL_METADATA,
    OLLAMA_MODEL,
)
from app.model_manager import get_memory_snapshot
from app.rag_pipeline import CampusIQPipeline

app = FastAPI(
    title="CampusIQ Local AI API",
    description="Private on-device university document assistant powered by Ollama + ChromaDB.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Single shared pipeline instance (lazy-loads embedding model on first use).
pipeline = CampusIQPipeline(auto_load_default=True)


# ------------------------------------------------------------------
# Pydantic Schemas
# ------------------------------------------------------------------
class HistoryMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    history: Optional[List[HistoryMessage]] = None
    top_k: int = Field(default=4, ge=1, le=10)
    doc_id: Optional[str] = None
    explain_simply: bool = False


class FeedbackRequest(BaseModel):
    query_id: str
    rating: str = Field(..., pattern="^(helpful|incorrect)$")


class RebuildRequest(BaseModel):
    chunk_size: int = Field(default=500, ge=150, le=2000)
    chunk_overlap: int = Field(default=100, ge=0, le=500)


# ------------------------------------------------------------------
# Health & System Status
# ------------------------------------------------------------------
@app.get("/health")
def health_check() -> Dict[str, object]:
    return {"status": "ok", "service": "CampusIQ Backend", "model": OLLAMA_MODEL}


@app.get("/status")
def system_status() -> Dict[str, object]:
    return {
        "ollama": pipeline.ollama.check_status(),
        "vector_store": {
            "total_chunks": pipeline.vector_store.count(),
            "document_count": len(pipeline.list_documents()),
            "chunk_size": pipeline.chunk_size,
            "chunk_overlap": pipeline.chunk_overlap,
            "top_k": pipeline.top_k,
        },
        "embedding_model": {
            "name": pipeline.embeddings.model_name,
            "loaded": pipeline.embeddings.is_loaded,
        },
        "model_metadata": MODEL_METADATA,
        "memory": get_memory_snapshot(),
    }


# ------------------------------------------------------------------
# Document Library Endpoints
# ------------------------------------------------------------------
@app.get("/documents")
def list_documents() -> Dict[str, object]:
    docs = pipeline.list_documents()
    return {
        "documents": docs,
        "total_documents": len(docs),
        "total_chunks": pipeline.vector_store.count(),
    }


@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)) -> Dict[str, object]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported. Please upload a valid .pdf document.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded PDF file is empty.")

    max_size_bytes = 50 * 1024 * 1024  # 50 MB safety limit for 8 GB RAM laptops
    if len(content) > max_size_bytes:
        raise HTTPException(
            status_code=400,
            detail="File exceeds 50 MB local safety limit. Upload a smaller academic PDF.",
        )

    tmp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(content)
            tmp_path = Path(tmp.name)

        record = pipeline.ingest_pdf(
            pdf_path=tmp_path,
            display_name=Path(file.filename).name,
            copy_to_uploads=True,
        )
        return {"status": "indexed", "document": record}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {exc}") from exc
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


@app.delete("/documents/{doc_id}")
def delete_document(doc_id: str) -> Dict[str, object]:
    try:
        return pipeline.remove_document(doc_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/documents/rebuild")
def rebuild_index(payload: RebuildRequest) -> Dict[str, object]:
    if payload.chunk_overlap >= payload.chunk_size:
        raise HTTPException(
            status_code=400,
            detail="chunk_overlap must be smaller than chunk_size.",
        )
    return pipeline.rebuild_index(
        chunk_size=payload.chunk_size,
        chunk_overlap=payload.chunk_overlap,
    )


# ------------------------------------------------------------------
# Chat & Feedback Endpoints
# ------------------------------------------------------------------
@app.post("/chat")
def chat(request: ChatRequest) -> Dict[str, object]:
    try:
        history = [m.model_dump() for m in request.history] if request.history else None
        return pipeline.answer_question(
            question=request.question,
            history=history,
            top_k=request.top_k,
            doc_id=request.doc_id,
            explain_simply=request.explain_simply,
            log_interaction=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {exc}") from exc


@app.post("/feedback")
def submit_feedback(request: FeedbackRequest) -> Dict[str, object]:
    try:
        return pipeline.record_feedback(request.query_id, request.rating)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/analytics")
def get_analytics() -> Dict[str, object]:
    return pipeline.get_analytics()


# ------------------------------------------------------------------
# Evaluation Endpoints
# ------------------------------------------------------------------
@app.get("/evaluation/questions")
def get_evaluation_questions() -> Dict[str, object]:
    q_path = EVALUATION_DIR / "questions.json"
    if not q_path.exists():
        return {"questions": [], "count": 0}
    with q_path.open("r", encoding="utf-8") as fh:
        questions = json.load(fh)
    return {"questions": questions, "count": len(questions)}


@app.get("/evaluation/latest")
def get_latest_evaluation() -> Dict[str, object]:
    def _load_json(name: str):
        path = EVALUATION_DIR / name
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    return {
        "baseline_summary": _load_json("baseline_summary.json"),
        "baseline_results": _load_json("baseline_results.json"),
        "improved_summary": _load_json("improved_summary.json"),
        "improved_results": _load_json("improved_results.json"),
    }


@app.post("/evaluation/run")
def run_evaluation_benchmark(chunk_size: int = 500, label: str = "custom") -> Dict[str, object]:
    """Trigger the reproducible 25-question evaluation script from the dashboard."""
    script_path = EVALUATION_DIR / "run_evaluation.py"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Evaluation script not found.")

    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script_path),
                "--chunk-size",
                str(chunk_size),
                "--label",
                label,
            ],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=900,
        )
        if proc.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=f"Evaluation failed: {proc.stderr[-1000:] or proc.stdout[-1000:]}",
            )
        return {
            "status": "completed",
            "label": label,
            "chunk_size": chunk_size,
            "output": proc.stdout[-2000:],
        }
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=504, detail="Evaluation timed out after 15 minutes.") from exc
