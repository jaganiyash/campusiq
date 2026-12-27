# CampusIQ — Final Submission Checklist

**Date:** December 28, 2026  
**Project Path:** `/Users/yashjagani/Downloads/ai intern/campusiq`  
**Git Status:** Prepared for review — **not** initialized or pushed yet (waiting for your approval).

---

## 1. Completed Tasks

- [x] **Upload limit consistency fixed:** Backend (`app/backend.py`) enforces `50 MB`; added `[server] maxUploadSize = 50` in `.streamlit/config.toml` so the Streamlit uploader, caption, and backend validation all agree on **50 MB**.
- [x] **Privacy wording made technically accurate:** Replaced `"100% On-Device (No Internet Needed)"` in `app/frontend.py` and `README.md` with: *"Document processing, retrieval and AI inference run locally after initial setup. Internet may be required for initial dependency and model downloads."*
- [x] **Historical evaluation results preserved untouched:**
  - `evaluation/baseline_*` (`500` tok): **92.0%** acc (23/25), Easy `90%`, Difficult `90%`, Abstention `100%`, Retrieval hit `85%`, Citation correctness `55%`, Unsupported `4%`, Latency `3.58s`.
  - `evaluation/improved_*` (`800` tok): **84.0%** acc (21/25), Difficult `70%`, Abstention `100%`, Retrieval hit `85%`, Citation correctness `55%`, Latency `3.89s`.
  - `evaluation/citation_fix_*` (`500` tok + `<SOURCE>` tags): **88.0%** acc (22/25), Citation correctness `55%`, Abstention `100%`, Easy citations `80%` (8/10).
- [x] **Evaluation report & README updated** to include all 3 preserved runs and honestly explain that `800`-token chunks decreased accuracy and did not improve overall citation correctness.
- [x] **`.gitignore` hardened** to exclude `.venv/`, Python caches, `.env` / `.env.*` (keeping `.env.example`), secrets/keys, `data/chroma_db/`, `data/uploads/`, `data/logs/`, `data/document_registry.json`, model weights (`.gguf`, `.bin`, `.safetensors`, `.pt`, `.pth`, `.onnx`, `ollama_models/`), and temp files.
- [x] **University classifications audited:** 14 Deemed-to-be (UGC Sec. 3), 9 State Private (UGC Sec. 2(f)), 1 Deemed-to-be (IoE; orig. State Private — Shiv Nadar), 1 Deemed-to-be (N-PPP Non-Profit — IIIT Hyderabad). *(Note: report file is named `research/university_research.md`.)*
- [x] **Light theme & contrast fixes applied** across all 5 Streamlit pages (`--theme.base light`, `.streamlit/config.toml`, unified CSS variables, light alert/code/expander/button styling).
- [x] **All reports present and checked:** `evaluation/evaluation_report.md`, `reports/failure_analysis.md`, `reports/technical_report.md`, `reports/tools_and_time.md`, `research/university_rankings.csv`, `research/university_rankings.xlsx`, `research/university_research.md`, `research/company_analysis.md`, `reports/pitch_script.md`, `reports/interview_questions.md`, `reports/final_submission_audit.md`.
- [x] **All 6 genuine PNG screenshots verified** in `assets/screenshots/` (`2940×1912`, valid PNGs) and embedded as a 2-column gallery in `README.md`.

---

## 2. Verification & Test Results (Actually Run)

| Check | Result |
|---|---|
| `pytest -q` | **15 / 15 passed** (`0.76s`) |
| `streamlit config show` | `maxUploadSize = 50`, `base = "light"` |
| Local Ollama status | `running = True`, `model = qwen3:1.7b`, `available = True` |
| Indexed PDF (`aicte_ug_cse_curriculum.pdf`) | `1` doc, `218` pages, `270` chunks (`chunk_size=500, overlap=100, top_k=4`) |
| Live answerable Q (`total credits`) | Returned **`163` credits** · Evidence: **`Strong`** · Pages `[15, 201, 18, 22]` |
| Live unanswerable Q (`hostel mess fee`) | **`abstained = True`** (`2.573s`) |
| Headless `AppTest` (all 5 pages) | `exc=0, err=0` on Home/Chat, Document Library, Analytics, Evaluation, About |
| Secret / credential scan | **CLEAN** — zero API keys, passwords, or private tokens found |

---

## 3. Repository Size Breakdown

| Folder | Size | Included in Git? |
|---|---:|---|
| `.venv/` | `2.0 GB` | **NO** (gitignored) |
| `data/` (ChromaDB index, logs, registry) | `6.5 MB` | **NO** (gitignored, regenerable) |
| `documents/` (public AICTE 218-page PDF) | `2.8 MB` | **YES** |
| `app/` | `360 KB` | **YES** |
| `evaluation/` (scripts + 3 benchmark runs) | `276 KB` | **YES** |
| `assets/` (6 app screenshots + 2 benchmark charts) | `5.0 MB` | **YES** |
| `research/` (CSV, XLSX, MD, generator) | `136 KB` | **YES** |
| `tests/` | `84 KB` | **YES** |
| `reports/` | `52 KB` | **YES** |
| **Total Submittable Repo Size** | **~8.7 MB** | Compact & GitHub-ready |

### Files to Commit
- `app/`, `evaluation/`, `research/`, `reports/`, `tests/`, `documents/`, `assets/screenshots/`, `.streamlit/config.toml`, `.env.example`, `.gitignore`, `requirements.txt`, `run.sh`, `README.md`, `LICENSE`, `FINAL_SUBMISSION_CHECKLIST.md`.

### Files Excluded (via `.gitignore`)
- `.venv/`, `__pycache__/`, `.pytest_cache/`, `.env`, `.env.*`, `data/chroma_db/`, `data/uploads/`, `data/logs/`, `data/document_registry.json`, `*.gguf`, `*.safetensors`, `*.bin`, `*.pt`, `*.onnx`, `.DS_Store`, `*.log`.

---

## 4. Remaining Manual Tasks (Before Submitting)

1. **Visual contrast spot-check** across your saved screenshots (all 6 genuine PNGs are now verified in `assets/screenshots/`).
2. **Confirm actual hours spent** in `reports/tools_and_time.md` (placeholders are clearly marked — do not leave unverified estimates).
3. **Record your 3-minute pitch video** using `reports/pitch_script.md`.
4. **Publish to GitHub** when ready using the commands below.

---

## 5. Exact Git Commands for Publishing (Run Only When Ready)

```bash
cd "/Users/yashjagani/Downloads/ai intern/campusiq"
git init
git branch -M main
git status          # Confirm .venv/ and data/ are NOT listed
git add .
git commit -m "Initial submission: CampusIQ local on-device university AI assistant"
git remote add origin https://github.com/<your-username>/campusiq.git
git push -u origin main
```

---

## 6. Known Limitations

- **Mixed/table PDF pages:** Fixed-window dense retrieval missed `Evaluation Scheme` (page 19) and `Semester I` table (page 29) — recommended fix: hybrid BM25 + dense retrieval and table-aware Markdown parsing.
- **Inline citations on long answers:** `qwen3:1.7b` occasionally omits inline `(PDF Page X)` tags on multi-part outputs (`D03`, `D05`, `D09`, `D10`), though the UI always displays the full supporting source passages right beside the answer.
- **ToC page trap:** On `D02`, the model echoed printed ToC number `168` from text body (flagged by post-validation).
- **Scanned PDFs:** Image-only PDFs are rejected cleanly (no OCR yet).
- **University headcounts:** Uniform audited full-time student counts are not published in one standardized public dataset; qualitative scale notes are disclosed transparently.
- **No automated visual pixel check:** Automated browser screenshot verification could not run because Chrome remote debugging is disabled on this machine.
