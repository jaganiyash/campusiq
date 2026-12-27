# Tools, Technologies & Time Report (One-Page Summary)

> **Honesty Note on Time Figures:** Exact session wall-clock time should be confirmed and adjusted by the applicant before final submission. Observed execution durations listed below reflect real command/tool runs recorded during development.

---

## 1. Core Technologies & Why They Were Chosen

| Layer | Tool / Model | Role in CampusIQ | Why Chosen |
|---|---|---|---|
| **Local LLM** | Ollama + `qwen3:1.7b` (Apache 2.0, Q4_K_M, ~1.4 GB) | Grounded answer generation on-device | 1.7B parameters (<4B requirement); fits comfortably in an **8 GB M3 MacBook Air**; `think=false` keeps answers fast and concise. |
| **Embeddings** | `sentence-transformers` (`all-MiniLM-L6-v2`, 384-dim) | Converts chunks & queries into local meaning vectors | Small (~90 MB), fast CPU execution (leaves unified memory free for Ollama), zero external API calls once cached. |
| **Vector Database** | ChromaDB (persistent local mode, cosine distance) | Stores chunks, embeddings & page metadata on disk | Simple Python API, zero separate DB server needed, telemetry disabled. |
| **PDF Processing** | PyMuPDF (`pymupdf`) + `tiktoken` (`cl100k_base`) | Page-by-page extraction, cleanup & token-aware chunking | Fast, accurate text extraction while strictly preserving 1-indexed PDF page numbers. |
| **Backend API** | FastAPI + Pydantic + Uvicorn | Typed REST API for ingestion, chat, feedback, analytics & eval | Clean separation between UI and RAG engine; auto-generated Swagger docs; easy error handling. |
| **Frontend UI** | Streamlit + Custom CSS + Plotly | 5-page commercial-style web interface | Rapid, clean, responsive UI with interactive charts, expanders, and file downloads. |
| **Monitoring & Eval** | `psutil`, `pandas`, `matplotlib`, `openpyxl`, `pytest` | Latency/RAM tracking, 25-Q benchmark, Excel formulas, unit tests | Reproducible quantitative measurement instead of subjective impressions. |

## 2. AI & Development Tools Used

- **Antigravity (AI Coding Assistant):** Helped architect modules, scaffold FastAPI/Streamlit code, write unit tests, run live system commands, debug package/install prompts, and organize public web research sources.
- **Public Web Search:** Used exclusively for **Part C** (publicly available university information and Reducate.ai / Planto.ai company pages) and locating the official public AICTE PDF URL. Never used by the local CampusIQ assistant to answer questions.

## 3. Time Allocation Log *(Applicant: please verify/confirm before submitting)*

| Phase / Task | Estimated / Observed Effort | Notes |
|---|---|---|
| Phase 1–2: Environment inspection & PDF selection | ~15 min *(confirm)* | Checked M3 8 GB RAM, 97 GB free disk, Python 3.13.6; sourced official 218-page AICTE UG CSE PDF. |
| Phase 3: Venv, dependencies, Ollama & model setup | ~20 min *(confirm)* | `pip install` (2m 38s), Homebrew Ollama 0.40.26 (4m 55s), `all-MiniLM-L6-v2` cache (43s), `qwen3:1.7b` pull. |
| Phase 4–5: Core RAG pipeline, FastAPI & 5-page Streamlit UI | ~45 min *(confirm)* | Modular `app/` package, citations, no-answer guard, analytics, export, feedback. |
| Phase 6–7: 25-Q benchmark & chunk-size experiment | Observed run time: `1m 41s` (500 tok) + `1m 48s` (800 tok) | Baseline (`92.0%` acc) beat 800-tok experiment (`84.0%`); retained 500 tok. |
| Phase 8: Part C (25 universities + company analysis) | ~30 min *(confirm)* | Public source verification, live-formula Excel workbook, CSV, and markdown analyses. |
| Phase 9–10: Documentation, pitch script, screenshots & QA | ~25 min *(confirm)* | Final README, failure analysis, pitch script, charts, pytest & live UI verification. |

## 4. Key Challenges Encountered & How They Were Solved

1. **8 GB Unified Memory Constraint (MacBook Air M3):** Selected `qwen3:1.7b` (Q4_K_M, ~1.4 GB) instead of 3B–4B models, kept `all-MiniLM-L6-v2` pinned to CPU, and capped LLM context at `num_ctx=4096` with `think=False`.
2. **AICTE PDF URL Migration:** Legacy `aicte-india.org` PDF links returned connection/404 errors; located the live official PDF at `www.aicte.gov.in/sites/default/files/Model_Curriculum/AICTE%20-%20UG%20CSE.pdf` (218 pages, 2 blank pages detected automatically).
3. **Interactive Homebrew Prompt:** Homebrew 5.1.6 paused on `[y/n]` confirmation for formula upgrades; resolved by monitoring logs and confirming explicitly.
4. **False-Positive Unanswerable Terms:** Checked candidate unanswerable terms directly in PDF text and caught substring traps (`"tuition"` inside `"intuition"`, `"dress code"` inside `"address code"`, and `"hostel"` inside the Induction guide) before finalizing `questions.json`.

## 5. Key Technical Decisions

- **Strict page-scoped chunking:** Chunks never span across PDF pages, guaranteeing every cited page number corresponds verbatim to its supporting passage.
- **Honest evidence labels:** Similarity scores are displayed as qualitative *Strong / Moderate / Insufficient* indicators — explicitly **not** calibrated probabilities.
- **Two-layer hallucination defense:** Retrieval-similarity no-answer gate before LLM generation **plus** strict grounded system prompt and fabricated-page post-check.

## 6. What I Would Build in Week One If Selected

1. **Hybrid Retrieval (BM25 + Dense Vector):** Combine keyword search with embeddings so exact course codes (e.g., `PCC CS-603`, `AU-101`) never miss in top-k retrieval.
2. **Table-Aware PDF Parsing:** Preserve structured credit tables as Markdown/JSON rows instead of flattened text to boost accuracy on multi-column semester tables.
3. **Cross-Encoder Reranker (Local):** Add a tiny local reranker (`ms-marco-MiniLM-L-6-v2`) to raise top-4 retrieval precision without raising LLM prompt size.
4. **Evaluation Automation in CI:** Expand the 25-question suite to 60+ human-audited questions and track regression deltas on every prompt or chunking change.
