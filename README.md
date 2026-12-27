# CampusIQ — Private On-Device University AI Assistant

> *Your university knowledge assistant. Private, local and intelligent.*

CampusIQ is a **local, privacy-first Retrieval-Augmented Generation (RAG) assistant** built for academic PDFs. It runs entirely on an everyday student laptop (**MacBook Air M3, 8 GB RAM**) using **Ollama (`qwen3:1.7b`)**, **Sentence Transformers (`all-MiniLM-L6-v2`)**, **ChromaDB**, **FastAPI**, and **Streamlit** — with **zero paid APIs and zero cloud LLM inference**.

---

## Problem Statement

University students and staff waste time hunting through 100–250+ page curriculum handbooks, credit tables, and policy PDFs. Uploading internal institutional documents to cloud AI APIs introduces data-privacy risks, vendor lock-in, and unpredictable token costs — while generic LLMs frequently hallucinate rules and credit counts.

## Solution

CampusIQ indexes official academic PDFs **locally** into a page-preserving vector database, retrieves only the most relevant passages, generates grounded answers via a `<4B` open-source Small Language Model on-device, and displays **verifiable PDF page numbers and exact excerpts** beside every answer — refusing to guess when evidence is missing.

---

## Key Features

- **5-Page Commercial-Grade Web UI:** Home / Chat, Document Library, Analytics Dashboard, Evaluation, and About / Technical Details.
- **Strict Page-Level Citations:** Every chunk belongs to a single PDF page so citations point verbatim to the source page and expandable passage.
- **Evidence Indicator (Honest):** Displays *Strong / Moderate / Insufficient* support based on cosine similarity thresholds (explicitly **not** presented as a calibrated probability).
- **Two-Layer No-Answer Guard:** Retrieval similarity threshold (`0.28`) **plus** strict grounded system prompt and fabricated-page post-check (**100% abstention** on all 5 unanswerable benchmark traps).
- **Original Product Extras:** Follow-up chat context, *Explain Simply* beginner toggle, side-by-side source comparison, local privacy boundary badge, conversation export (`TXT` / `CSV`), helpful/incorrect feedback logging, and live *Evaluation Mode* from the dashboard.
- **Reproducible Benchmark Suite:** 25 verified questions (`10` easy, `10` difficult, `5` unanswerable), separate app & Ollama RAM monitoring via `psutil`, and a controlled chunk-size experiment (`500` vs `800` tokens).
- **Part C Industry Research:** Scored analysis of **25 private Indian universities** (with live Excel formulas) + public company analysis of **Reducate.ai & Planto.ai**.

---

## Architecture Diagram

```mermaid
flowchart LR
    U["Student / Evaluator (Browser)"] --> ST["Streamlit Frontend (127.0.0.1:8501)"]
    ST -->|REST JSON| FA["FastAPI Backend (127.0.0.1:8000)"]
    FA --> DP["PyMuPDF PDF Processor + Page Chunking"]
    DP --> EMB["Local Embeddings (all-MiniLM-L6-v2, CPU)"]
    EMB --> DB[("ChromaDB Persistent Store (data/chroma_db)")]
    FA --> RET["Top-K Retrieval + Evidence Guard"]
    RET --> DB
    RET --> CIT["Citation Formatter & Fabricated-Page Check"]
    RET --> LLM["Local Ollama (127.0.0.1:11434) — qwen3:1.7b"]
    LLM --> CIT
    CIT --> FA
    FA --> LOG[("Local Query Log (JSONL)")]
```

## RAG Pipeline Workflow

1. **PDF Ingestion:** PyMuPDF extracts cleaned text page by page, skipping blank pages and rejecting empty/invalid/password-protected PDFs.
2. **Page-Scoped Chunking:** `tiktoken` (`cl100k_base`) splits long pages into overlapping token windows (`default: 500 tokens, 100 overlap`) without crossing page boundaries.
3. **Local Embeddings:** `all-MiniLM-L6-v2` (384-dim, CPU, L2-normalized) generates vectors locally with `local_files_only=True` after caching.
4. **Vector Retrieval:** ChromaDB returns the top-k passages by cosine similarity (`~8.9 ms` avg).
5. **No-Answer Gate & Generation:** Low-similarity queries abstain immediately; supported queries call local `qwen3:1.7b` (`think=False`, `temperature=0.1`) with a strict grounding prompt.
6. **Verification & Logging:** Post-checks extract cited page numbers, flag any page not in retrieved context, and log latency/RAM metrics locally.

---

## Technology Stack

| Layer | Technology | Notes |
|---|---|---|
| **Local LLM** | Ollama + `qwen3:1.7b` | `Q4_K_M`, 1.4 GB, **Apache 2.0**, `1.7B` HF card / `2.0B` Ollama metadata (<4B cap) |
| **Embeddings** | `sentence-transformers` (`all-MiniLM-L6-v2`) | 384-dim, ~90 MB, CPU-only |
| **Vector DB** | ChromaDB | Persistent local storage, cosine distance, telemetry disabled |
| **PDF Parsing** | PyMuPDF (`pymupdf`) + `tiktoken` | Preserves 1-indexed PDF page numbers |
| **Backend** | Python 3.13 + FastAPI + Pydantic | Typed REST API on `127.0.0.1:8000` |
| **Frontend** | Streamlit + Custom CSS + Plotly | Responsive 5-page UI on `127.0.0.1:8501` |
| **Evaluation** | `pandas`, `psutil`, `matplotlib`, `pytest` | Real latency, separate process RAM, reproducible CSV/JSON |

---

## Quick Start (macOS — Under 10 Minutes After Downloads)

### 1. Install Ollama & Pull the Local Model (<4B)
```bash
brew install ollama
ollama serve                 # Keep running in a terminal (or: brew services start ollama)
ollama pull qwen3:1.7b       # ~1.4 GB, Apache 2.0
```

### 2. Clone & Set Up Python Environment
```bash
git clone <your-repo-url> campusiq
cd campusiq
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Run CampusIQ (Single Command)
```bash
chmod +x run.sh
./run.sh
```
Open **http://127.0.0.1:8501** in your browser. The bundled **218-page AICTE UG CSE Model Curriculum (2022)** auto-indexes locally on first launch (~5.7 seconds).

### 4. Run Tests & Reproducible Evaluation
```bash
pytest -v
python evaluation/run_evaluation.py --chunk-size 500 --label baseline
python evaluation/run_evaluation.py --chunk-size 800 --label improved
python evaluation/generate_charts.py
```

---

## Benchmark Results (Actual Measured Values — All Runs Preserved)

Evaluated on `aicte_ug_cse_curriculum.pdf` (218 pages) across **25 questions** (`10` easy, `10` difficult, `5` unanswerable), MacBook Air M3 **8 GB RAM**:

| Metric | Baseline (`500` tok) | Experiment (`800` tok) | Citation Fix (`500` tok + `<SOURCE>`) |
|---|---:|---:|---:|
| **Chunks Indexed** | `270` | `220` | `270` |
| **Overall Accuracy (25 Qs)** | **`92.0%`** (23/25) | `84.0%` (21/25) | `88.0%` (22/25) |
| **Easy / Difficult / Unanswerable** | `90% / 90% / 100%` | `90% / 70% / 100%` | `90% / 80% / 100%` |
| **Retrieval Hit Rate** | `85.0%` | `85.0%` | `85.0%` |
| **Citation Correctness** | `55.0%` | `55.0%` | `55.0%` |
| **Unsupported Claim Rate** | `4.0%` (1/25) | `4.0%` (1/25) | `4.0%` (1/25) |
| **Avg Latency (Retrieval + LLM)** | **`3.58s`** (`0.009s` + `3.565s`) | `3.89s` | `3.83s` |
| **Avg Memory (App / Ollama RSS)** | `169.6 MB / 1,929.8 MB` | `209.6 MB / 1,803.6 MB` | `98.3 MB / 1,687.5 MB` |

> **Honest takeaway:** Increasing chunk size from `500` to `800` tokens **reduced** overall accuracy (`92% → 84%`), reduced difficult accuracy (`90% → 70%`), and **did not improve** overall citation correctness (`55%`). On the separate `citation_fix` pass, easy-question citations improved (`70% → 80%`, fixing `E02`, `E08`, and `D08`), while longer multi-part answers omitted inline page tags, keeping overall citation correctness at `55%`. Full details and 3 worst failures: [`evaluation/evaluation_report.md`](evaluation/evaluation_report.md) and [`reports/failure_analysis.md`](reports/failure_analysis.md).

![Benchmark Comparison](assets/screenshots/eval_comparison_metrics.png)

![Latency and Memory](assets/screenshots/eval_latency_memory.png)

## Screenshots

| Home / Chat | Answer with PDF Citations |
| :---: | :---: |
| ![CampusIQ Home](assets/screenshots/01_home.png) | ![Chat with Citations](assets/screenshots/02_chat_with_citations.png) |
| *Landing screen with suggested questions & local privacy status* | *Grounded answer with expandable source excerpts* |

| Document Library | Analytics Dashboard |
| :---: | :---: |
| ![Document Library](assets/screenshots/03_document_library.png) | ![Analytics Dashboard](assets/screenshots/04_analytics_dashboard.png) |
| *Indexed PDF (`218` pages, `270` chunks, `50 MB` limit)* | *Live query metrics, latency & evidence charts* |

| Evaluation & Benchmark | About / Technical Details |
| :---: | :---: |
| ![Evaluation Page](assets/screenshots/05_evaluation.png) | ![Technical Architecture](assets/screenshots/06_technical_architecture.png) |
| *25-question benchmark comparison (`500` vs `800` tokens)* | *Model specs, local RAG flow & privacy details* |

---

## Repository Structure

```text
campusiq/
├── app/                     # FastAPI backend, RAG pipeline, Streamlit UI
├── documents/               # Bundled public AICTE UG CSE PDF (218 pages) + README
├── evaluation/              # 25-Q benchmark, runner, CSV/JSON results, charts, report
├── research/                # Reducate/Planto analysis + 25 Indian universities (CSV/XLSX/MD)
├── reports/                 # Technical report, failure analysis, audit, pitch & interview Q&As
├── tests/                   # 15 automated pytest unit/integration tests
├── assets/screenshots/      # Real app & benchmark visuals
├── run.sh                   # One-command macOS launcher
└── requirements.txt
```

---

## Privacy Explanation

- **Local Execution After Setup:** Document processing, retrieval, and AI inference run locally after initial setup. Internet may be required for initial dependency and model downloads (Python packages, Ollama, `qwen3:1.7b`, `all-MiniLM-L6-v2`, and optional `tiktoken` cache).
- **Local Data Storage:** Uploaded PDF text, ChromaDB vectors, query logs, feedback, and exports stay on this machine (`127.0.0.1`) and are never transmitted to any paid or cloud LLM API.

## Known Limitations & Future Improvements

- **Known Limitations:** Plain-text PDF table extraction can lose row alignment (`D08`); mixed-topic pages can dilute embeddings (`E07`/`D01`); small models occasionally copy printed ToC page numbers (`D02`); scanned image-only PDFs are rejected (no OCR yet).
- **Roadmap:** Hybrid BM25 + dense retrieval, Markdown/JSON table-aware parsing, local cross-encoder reranking, explicit `PDF_PAGE` labeling vs printed footers, and optional local OCR (`tesseract`) for scanned handbooks.

---

## License

Code is released under the **MIT License** (`LICENSE`). The bundled AICTE curriculum PDF is a public Government of India educational document (`https://www.aicte.gov.in/sites/default/files/Model_Curriculum/AICTE%20-%20UG%20CSE.pdf`). Model `qwen3:1.7b` is licensed under **Apache 2.0**.
