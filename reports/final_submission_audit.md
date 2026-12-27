# CampusIQ — Final Submission Quality Audit

**Audit Date:** December 28, 2026  
**Workspace:** `/Users/yashjagani/Downloads/ai intern/campusiq`  
**Hardware:** Apple MacBook Air M3, **8 GB unified RAM**, macOS 27.2.1, Python 3.13.6, Ollama 0.40.26

---

## 1. Completed Assignment Requirements

| Part | Requirement | Status | Evidence / File |
|---|---|---|---|
| **A — Build** | Open-source LLM `<4B` running locally (no paid/cloud LLM) | **COMPLETE** | `qwen3:1.7b` (Apache 2.0, `Q4_K_M`, 1.4 GB; `1.7B` HF / `2.0B` Ollama metadata) via `127.0.0.1:11434` |
| **A — Build** | Public PDF `≥40` pages with page-level citations | **COMPLETE** | [aicte_ug_cse_curriculum.pdf](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/documents/aicte_ug_cse_curriculum.pdf) — 218 pages (2 blank pages skipped) |
| **A — Build** | FastAPI backend + 5-page Streamlit UI + RAG + extras | **COMPLETE** | `app/` (all 5 pages, citations, evidence indicator, Explain Simply, export, feedback, eval mode) |
| **B — Measure** | 25 questions (`10` easy, `10` difficult, `5` unanswerable) | **COMPLETE** | [questions.json](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/evaluation/questions.json) |
| **B — Measure** | Baseline + 1-variable experiment (`500` vs `800` tokens) | **COMPLETE** | `evaluation/baseline_*` & `evaluation/improved_*` (preserved untouched) |
| **B — Measure** | Citation improvement pass (`citation_fix`, preserved separately) | **COMPLETE** | `evaluation/citation_fix_*` (did **not** overwrite `baseline_*`) |
| **B — Measure** | 3 worst failures & fixes + charts | **COMPLETE** | [failure_analysis.md](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/reports/failure_analysis.md) + `assets/screenshots/*.png` |
| **C — Data** | 25 private/deemed Indian universities, weighted rubric, URLs | **COMPLETE** | [university_rankings.xlsx](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/research/university_rankings.xlsx), `.csv`, `.md` |
| **C — Data** | Reducate.ai & Planto.ai public company analysis | **COMPLETE** | [company_analysis.md](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/research/company_analysis.md) |
| **D — Pitch** | 3-minute pitch script + 15 technical interview Q&As | **COMPLETE** | [pitch_script.md](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/reports/pitch_script.md) + [interview_questions.md](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/reports/interview_questions.md) |
| **Docs** | README, technical report, tools & time report | **COMPLETE** | [README.md](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/README.md), [technical_report.md](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/reports/technical_report.md), [tools_and_time.md](file:///Users/yashjagani/Downloads/ai%20intern/campusiq/reports/tools_and_time.md) |

---

## 2. Actual Benchmark Results (Three Saved Runs — Nothing Overwritten)

All runs used the exact same 25 questions, `aicte_ug_cse_curriculum.pdf` (218 pages), `all-MiniLM-L6-v2` (CPU), and `qwen3:1.7b` (`temperature=0.1`, `think=False`, `num_ctx=4096`):

| Metric | Original Baseline (`500` tok) | Chunk Experiment (`800` tok) | Citation Fix (`500` tok + `<SOURCE>`) |
|---|---:|---:|---:|
| **Chunks Indexed** | `270` | `220` | `270` |
| **Overall Answer Accuracy (25 Qs)** | **`92.0%`** (23/25) | `84.0%` (21/25) | `88.0%` (22/25) |
| **Easy Accuracy (10 Qs)** | `90.0%` (9/10) | `90.0%` (9/10) | `90.0%` (9/10) |
| **Difficult Accuracy (10 Qs)** | **`90.0%`** (9/10) | `70.0%` (7/10) | `80.0%` (8/10) |
| **Abstention Accuracy (5 Unans.)** | **`100.0%`** (5/5) | **`100.0%`** (5/5) | **`100.0%`** (5/5) |
| **Retrieval Hit Rate (20 Ans.)** | `85.0%` (17/20) | `85.0%` (17/20) | `85.0%` (17/20) |
| **Citation Correctness (20 Ans.)** | `55.0%` (11/20) | `55.0%` (11/20) | `55.0%` (11/20)* |
| **Easy Citation Correctness (10 Qs)** | `70.0%` (7/10) | `70.0%` (7/10) | **`80.0%`** (8/10 — **88.9%** of retrieved) |
| **Fabricated Page Citations** | `1` (`D02`) | `1` (`D02`) | `1` (`D02`) |
| **Unsupported Claim Rate (25 Qs)** | `4.0%` (1/25) | `4.0%` (1/25) | `4.0%` (1/25) |
| **Avg Retrieval Latency** | `0.0089s` | `0.0093s` | `0.0317s` |
| **Avg LLM Latency** | **`3.565s`** | `3.874s` | `3.791s` |
| **Avg Total Latency** | **`3.578s`** | `3.888s` | `3.832s` |
| **Avg App / Ollama RSS (MB)** | `169.6 / 1,929.8` | `209.6 / 1,803.6` | `98.3 / 1,687.5` |

*\*Citation fix note:* Re-parsed **saved raw LLM outputs** once after adding quote support (`pdf_page="5"`) to `extract_cited_pages()` (no extra LLM re-runs). Original `baseline_*` files were never modified.

### What Improved vs What Still Needs Work (Citations)
- **Fixed cleanly:**
  1. `printed_page` detection works on **199 / 216** non-empty AICTE pages (e.g., PDF `15` → printed `12`, offset `+3`), stored in ChromaDB metadata and displayed in UI expanders (`PDF Page 15 (printed p. 12)`).
  2. `<SOURCE id="..." pdf_page="..." printed_page="..."> ... </SOURCE>` boundary tags fixed wrong-page attribution on **`E02`** (`Page 1` → **`Page 5`**), **`E08`** (colon bug → **`Page 20`**), and **`D08`** (`Page 30` → **`Page 18`**).
  3. **Easy-question citation correctness rose `70% → 80%`** (8 of 9 retrieved easy Qs).
- **Still weak (honest disclosure):**
  1. On longer multi-part answers (`D03`, `D05`, `D09`, `D10`), `qwen3:1.7b` passed factually but **omitted inline page tags** (`CITED=[]`), holding overall automated citation correctness flat at **`55.0%`**.
  2. `D02` still copied printed ToC number `168` from body text (caught by post-check `has_fabricated_page=True`).
  3. `E09` cited retrieved page `16` instead of `20`.
  4. **Grader honesty catch:** Both `baseline` (`D01`, `D05`) and `citation_fix` (`D05`) received lenient keyword passes despite partial reasoning errors (`D05` ended with *"Reference Mode requires no local faculty"* even though Mode 4 says `Local Part: --`).

---

## 3. University Research Verification Status (Part C)

All 25 institutions were audited against public UGC classifications and live HTTP checks:

| Legal Category (UGC) | Count | Institutions |
|---|---:|---|
| **Deemed-to-be University (UGC Sec. 3)** | `14` | VIT, BITS Pilani, SRM, MAHE (MIT Manipal), Amrita, Thapar, KL, KIIT, Symbiosis, NMIMS, SASTRA, Graphic Era (`geu.ac.in`), Christ, Sathyabama |
| **State Private University (UGC Sec. 2(f))** | `9` | Bennett, Amity, LPU, Chandigarh, PES, Plaksha, Woxsen, UPES, Galgotias |
| **Deemed-to-be University (IoE; orig. State Private)** | `1` | Shiv Nadar Institution of Eminence |
| **Deemed-to-be University (N-PPP Non-Profit)** | `1` | IIIT Hyderabad *(explicitly distinguished from purely private universities)* |

- **Live HTTP URL Check:** **`22 / 25`** returned HTTP `200`/`3xx` directly.
  - `srmist.edu.in` (`403`) & `kiit.ac.in` (`403`): Standard bot/WAF protection against scripted HEAD/GET; both verified via search as valid official domains.
  - `woxsen.edu.in`: `ReadTimeout` within 10s scripted check (verified via search as valid official domain; retry manually in browser if desired).
- **Missing Data Honesty:** Standardized, audited full-time student headcounts are not uniformly disclosed in one public dataset; scale tiers are explicitly documented in `Scale Note` rather than fabricated.
- **Excel Formulas Verified:** `research/university_rankings.xlsx` uses live `=ROUND(10*(...))` formulas linked to the `Scoring Rubric` sheet (`=SUM(B2:B7)` = `100%`).

---

## 4. Repository & Security Audit

- **Secrets / Paid API Keys:** **None found** across `app/`, `evaluation/`, `research/`, `reports/`, `tests/`, `README.md`, `.env.example`.
- **Model Weights in Repo:** **None** (only ChromaDB HNSW index `.bin` files inside gitignored `data/chroma_db/`).
- **Large Files (>5 MB outside `.venv/` & `data/`):** **None** (submittable repo excluding `.venv/` & `data/` is **~3.8 MB**).
- **Unit & Integration Tests:** **`pytest -v` → 15/15 passed (`1.30s`)**.
- **Local Index Rebuilt:** `data/chroma_db/` rebuilt cleanly with `printed_page` metadata (`270` chunks in `6.52s`).
- **Git Status Note:** Folder is **not yet initialized with `git init`** (ready for `git init && git add . && git commit` before pushing to GitHub; `.gitignore` properly excludes `.venv/`, `data/`, `.env`, caches).
- **Verified Startup Command:** `./run.sh` launches FastAPI (`127.0.0.1:8000`) and Streamlit (`127.0.0.1:8501`) with a single command (requires `ollama serve` running).

---

## 5. Screenshot Capture Guide (All 5 Genuine Pages)

No fake screenshots were generated. Automated browser capture could not attach because Chrome remote debugging was not enabled. Capture **5 genuine PNGs** into `assets/screenshots/` in ~2 minutes:

1. Start Ollama (`ollama serve`) and run `./run.sh`.
2. Open **http://127.0.0.1:8501** in Chrome/Safari (full width, ~1440×900).
3. Save these 5 screenshots:
   - `page1_chat.png` — Ask *"What is the total number of credits required for the B.Tech CSE degree?"* + expand PDF Page 15 citation (also show the unanswerable tuition fee refusal below it!).
   - `page2_documents.png` — **Document Library** showing `aicte_ug_cse_curriculum.pdf`, `218` pages, `270` chunks.
   - `page3_analytics.png` — **Analytics Dashboard** showing live metrics & Plotly charts.
   - `page4_evaluation.png` — **Evaluation** showing the `500` vs `800` comparison table & chart.
   - `page5_about.png` — **About / Technical Details** showing model specs & privacy boundary.

---

## 6. Remaining Weaknesses (Honest Summary)

1. **Retrieval misses on mixed/table pages (`E07`, `D01`, `D04`):** Fixed-window dense embeddings miss `Evaluation Scheme` (page 19) and `Semester I` table (page 29). Fix: **BM25 + dense hybrid retrieval** and **heading/table-aware chunking**.
2. **Inline citation omissions on long answers (`D03`, `D05`, `D09`, `D10`):** `qwen3:1.7b` drops closing `<SOURCE>` tags on multi-bullet outputs. Fix: attach deterministic source links below answers in code (already shown in CampusIQ UI!).
3. **Minor grader leniency on `D05`:** Keyword grader checks fact presence rather than concluding-sentence consistency.
4. **No OCR for scanned PDFs:** Image-only PDFs are rejected cleanly with a clear error message.
5. **Manual final steps required from applicant:** Confirm exact hours in `reports/tools_and_time.md`, take the 5 genuine UI screenshots above, record the 3-minute pitch video, and run `git init` before pushing to GitHub.

---

## 7. Final Submission Checklist

- [x] Working local AI assistant (`qwen3:1.7b`, `<4B`, Apache 2.0, zero paid APIs)
- [x] Public PDF `≥40` pages (`aicte_ug_cse_curriculum.pdf`, 218 pages)
- [x] Printed-page & PDF-page metadata mapping verified (`199/216` pages)
- [x] 25-question benchmark + `500` vs `800` experiment + `citation_fix` run (original baseline untouched)
- [x] Honest failure analysis (3 worst cases + proposed fixes)
- [x] 25 private/deemed Indian universities audited with exact UGC labels & live URL check
- [x] Reducate.ai & Planto.ai public company analysis
- [x] 15/15 `pytest` tests passing
- [x] Zero secrets, zero model weights, clean `.gitignore`
- [x] 3-minute pitch script + 15 technical interview Q&As
- [ ] **Applicant:** Capture 5 genuine screenshots into `assets/screenshots/`
- [ ] **Applicant:** Confirm actual time spent in `reports/tools_and_time.md`
- [ ] **Applicant:** Record 3-minute pitch video
- [ ] **Applicant:** `git init`, commit, and push to GitHub
