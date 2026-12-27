# CampusIQ — Technical Architecture Report

## 1. Design Goals & Hardware Constraints

CampusIQ was engineered specifically for **local, private execution on an everyday student laptop**:
- **Device:** Apple MacBook Air M3 (**8 GB unified RAM**, 97 GB available disk, macOS 27.2.1, Python 3.13.6).
- **Zero Paid APIs / Zero Cloud LLM Calls:** Every inference, embedding, and PDF parse executes locally (`127.0.0.1`).
- **Explainable Architecture:** Clean, modular Python modules with minimal abstractions and transparent heuristics.

## 2. System Components

1. **PDF Processor (`app/document_processor.py`):** PyMuPDF (`pymupdf`) extracts text page by page, cleans hyphenated line breaks and control characters, skips blank pages (`[2, 214]` in the 218-page AICTE PDF), detects invalid/password-protected/empty PDFs, and performs **page-scoped token chunking** (`tiktoken cl100k_base`) so citations always map cleanly to a single PDF page.
2. **Local Embedding Service (`app/embeddings.py`):** `sentence-transformers` running `all-MiniLM-L6-v2` (384-dim, ~90 MB, L2-normalized) pinned to **CPU** so Apple Silicon unified memory stays free for Ollama. Attempts `local_files_only=True` first to avoid unnecessary outbound network calls after caching.
3. **Vector Store (`app/vector_store.py`):** Persistent local `ChromaDB` (`data/chroma_db/`) configured with cosine distance (`hnsw:space: cosine`) and `anonymized_telemetry=False`.
4. **Local LLM Manager (`app/model_manager.py`):** Talks strictly to `http://127.0.0.1:11434` (Ollama 0.40.26). Runs **`qwen3:1.7b`** (`Q4_K_M`, 1.4 GB, **Apache 2.0**, `1.7B` HF card / `2.0B` reported by Ollama metadata — well below the 4B cap). Uses `think=False` to disable verbose chain-of-thought traces for crisp ~3.5s latency on 8 GB RAM, plus regex `<think>` tag cleanup fallback.
5. **Citations & Evidence Guard (`app/citations.py`):** Formats verifiable excerpts, applies a **two-layer no-answer guard** (pre-LLM similarity gate at `0.28` + strict grounded prompt), labels support heuristically as *Strong / Moderate / Insufficient* (explicitly **not** calibrated probabilities), and runs post-generation fabricated-page checks.
6. **RAG Orchestrator (`app/rag_pipeline.py`):** Coordinates ingestion, deletion, index rebuilds, follow-up query continuity, "Explain Simply" mode, JSONL query logging, user feedback (`helpful`/`incorrect`), and live analytics computation.
7. **FastAPI Backend (`app/backend.py`):** Typed Pydantic REST API (`127.0.0.1:8000`) with CORS restricted to local Streamlit (`localhost:8501`).
8. **Streamlit Frontend (`app/frontend.py`):** 5-page responsive Apple-inspired UI (`Home / Chat`, `Document Library`, `Analytics Dashboard`, `Evaluation`, `About / Technical Details`) with custom CSS, Plotly charts, side-by-side citations, and TXT/CSV export.

## 3. Verified Privacy Boundary

| Operation | Runs Where? | Internet Required? |
|---|---|---|
| PDF text extraction & chunking | Local CPU (PyMuPDF) | **No** |
| Embedding generation (after cache) | Local CPU (`all-MiniLM-L6-v2`) | **No** |
| Vector storage & similarity search | Local disk (`data/chroma_db/`) | **No** |
| LLM answer generation | Local Ollama (`127.0.0.1:11434`) | **No** |
| Query history, feedback, exports | Local disk (`data/logs/`) | **No** |
| Installing dependencies / pulling model weights | Initial setup only | **Yes (one-time)** |

## 4. Actual Runtime Footprint (Measured on M3, 8 GB RAM)

- **Index 218 pages → 270 chunks (500 tok):** `5.65s`
- **Retrieval latency (top-4 cosine search):** `8.9 ms` average
- **End-to-end QA latency (incl. `qwen3:1.7b`):** `3.58s` average
- **Process memory (reported separately):** Python FastAPI/eval RSS avg `169.6 MB` (peak `253.9 MB`) | Ollama process RSS avg `1,929.8 MB` (peak `2,041.5 MB`) — **~2.1 GB combined**, leaving generous headroom on an 8 GB MacBook Air.

## 5. Quality Verification & Test Coverage

- **Unit & Integration Tests (`pytest`):** 12 automated tests covering PDF cleanup, empty/invalid PDF rejection, page-number preservation, chunk overlap, citation deduplication, evidence levels, fabricated-page detection, abstention detection, end-to-end ingest/answer/feedback/delete (`12 passed in 0.52s`).
- **API Validation:** Verified `/health`, `/documents`, `/evaluation/questions`, and `400` rejections for non-PDF and empty uploads.
- **Honest Experimentation:** Tested `chunk_size=500` (`92.0%` acc, `3.58s`) vs `chunk_size=800` (`84.0%` acc, `3.89s`), retained `500` based on data, and documented exact failure root causes in [`failure_analysis.md`](failure_analysis.md).
