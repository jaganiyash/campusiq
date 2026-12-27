# CampusIQ Evaluation Report — Controlled Chunk-Size Experiment

> **Experiment Protocol:** Every variable was held constant except **`chunk_size`** (`500` tokens vs `800` tokens).
> - **Document:** `aicte_ug_cse_curriculum.pdf` (218 pages; pages 2 and 214 blank)
> - **Questions:** 25 (`10` easy, `10` difficult, `5` unanswerable) — [`questions.json`](questions.json)
> - **LLM:** `qwen3:1.7b` via local Ollama (`Q4_K_M`, 1.4 GB, `temperature=0.1`, `think=False`, `num_ctx=4096`)
> - **Embeddings:** `all-MiniLM-L6-v2` (384-dim, local CPU)
> - **Held Constant:** `chunk_overlap=100`, `top_k=4`, system prompt, grading rubric
> - **Hardware:** Apple MacBook Air M3, **8 GB unified RAM**, macOS 27.2.1

---

## 1. Before-and-After Comparison Table (Actual Measured Results)

| Metric | Baseline (`500` tokens) | Experiment (`800` tokens) | Delta (`800 − 500`) | Verdict |
|---|---:|---:|---:|---|
| **Indexed Chunks** | `270` | `220` | `−50 chunks` | Fewer, larger chunks |
| **PDF Ingestion Time (s)** | `5.65s` | `5.93s` | `+0.28s` | Negligible difference |
| **Overall Answer Accuracy (25 Qs)** | **`92.0%`** (23/25) | `84.0%` (21/25) | **`−8.0 pp`** | Baseline better |
| **Answerable Accuracy (20 Qs)** | **`90.0%`** (18/20) | `80.0%` (16/20) | **`−10.0 pp`** | Baseline better |
| **Easy Accuracy (10 Qs)** | `90.0%` (9/10) | `90.0%` (9/10) | `0.0 pp` | Tied |
| **Difficult Accuracy (10 Qs)** | **`90.0%`** (9/10) | `70.0%` (7/10) | **`−20.0 pp`** | Baseline better |
| **Abstention Accuracy (5 Unans.)** | **`100.0%`** (5/5) | **`100.0%`** (5/5) | `0.0 pp` | Tied (perfect) |
| **Retrieval Hit Rate (20 Ans.)** | `85.0%` (17/20) | `85.0%` (17/20) | `0.0 pp` | Unchanged |
| **Citation Correctness (20 Ans.)** | `55.0%` (11/20) | `55.0%` (11/20) | `0.0 pp` | Unchanged |
| **Fabricated Page Count** | `1` (`D02`) | `1` (`D02`) | `0` | Same ToC trap |
| **Unsupported Claim Rate (25 Qs)** | `4.0%` (1/25) | `4.0%` (1/25) | `0.0 pp` | Unchanged |
| **Avg Retrieval Latency (s)** | `0.0089s` | `0.0093s` | `+0.0004s` | Sub-10 ms on both |
| **Avg Local LLM Latency (s)** | **`3.565s`** | `3.874s` | `+0.309s` | Baseline faster |
| **Avg Total Latency (s)** | **`3.578s`** | `3.888s` | `+0.310s` | Baseline faster |
| **Avg Python App RSS (MB)** | **`169.6 MB`** | `209.6 MB` | `+40.0 MB` | Baseline leaner |
| **Peak Python App RSS (MB)** | **`253.9 MB`** | `579.6 MB` | `+325.7 MB` | Baseline leaner |
| **Avg Ollama Process RSS (MB)** | `1,929.8 MB` | `1,803.6 MB` | `−126.2 MB` | ~1.8–1.9 GB |
| **Peak Ollama Process RSS (MB)** | `2,041.5 MB` | `1,993.8 MB` | `−47.7 MB` | Fits in 8 GB RAM |

---

## 2. Key Scientific Conclusion — Why We Retained `500` Tokens

Increasing `chunk_size` from `500` to `800` tokens **did not improve retrieval or citation accuracy**, and **reduced overall answer accuracy from `92.0%` to `84.0%`** while adding `+0.31s` average latency and higher peak Python memory.

- **Why:** In a 218-page academic PDF with **mixed-topic pages and dense tables**, larger 800-token chunks bundle unrelated content into the same embedding vector, diluting similarity scores (for example, `D08` dropped from top similarity **`0.6971` → `0.5213`**, causing `qwen3:1.7b` to guess an equal `5 / 5 / 5` split instead of `3 / 6 / 6`).
- **Decision:** Keep **`500` tokens** as the production default in CampusIQ, and target **retrieval quality & table parsing** (hybrid BM25 + dense search, Markdown table extraction, and explicit PDF-vs-printed page warnings) rather than blindly enlarging chunks.

---

## 3. Distinguishing the Four Evaluation Dimensions

1. **Answer Correctness** checks whether required facts appear without false abstention. (Note on grading honesty: in `baseline`, `D01` scored 3/4 keyword groups — missing `60%` — even though retrieval missed page 19. On manual audit, `D01` should be considered a **false partial pass**, bringing strict manual baseline accuracy to ~88% / 22 of 25.)
2. **Retrieval Relevance** checks whether at least one expected PDF page appeared in top-4 retrieved chunks (`85.0%` on both runs).
3. **Citation Correctness** requires ≥1 cited page, **0 fabricated pages**, and ≥1 expected page (`55.0%` on both runs — heavily impacted by printed-vs-PDF page confusion and a `Page: 20` colon formatting edge case on `E08`).
4. **Abstention Correctness** checks refusal on all 5 genuinely absent questions (`U01`–`U05`): **`100.0%` (5/5)** on both runs!

---

## 4. Visual Charts

![Baseline vs Experiment Metrics](../assets/screenshots/eval_comparison_metrics.png)

![Latency and Process Memory Comparison](../assets/screenshots/eval_latency_memory.png)

Raw artifacts:
- [`baseline_results.csv`](baseline_results.csv) | [`baseline_results.json`](baseline_results.json) | [`baseline_summary.json`](baseline_summary.json)
- [`improved_results.csv`](improved_results.csv) | [`improved_results.json`](improved_results.json) | [`improved_summary.json`](improved_summary.json)
- [`citation_fix_results.csv`](citation_fix_results.csv) | [`citation_fix_results.json`](citation_fix_results.json) | [`citation_fix_summary.json`](citation_fix_summary.json)

---

## 5. Preserved Follow-Up Run — Citation Fix (`500` tokens + `<SOURCE>` tags)

A separate follow-up run (`citation_fix`, preserving original `baseline_*` untouched) added printed-page detection (`199/216` pages), `<SOURCE id="..." pdf_page="..." printed_page="..."> ... </SOURCE>` boundary tags, and quote/colon regex parsing:

| Metric | Original Baseline (`500` tok) | Experiment (`800` tok) | Citation Fix (`500` tok) |
|---|---:|---:|---:|
| **Overall Answer Accuracy (25 Qs)** | **`92.0%`** (23/25) | `84.0%` (21/25) | `88.0%` (22/25) |
| **Difficult Accuracy (10 Qs)** | **`90.0%`** (9/10) | `70.0%` (7/10) | `80.0%` (8/10) |
| **Unanswerable Abstention (5 Qs)** | **`100.0%`** (5/5) | **`100.0%`** (5/5) | **`100.0%`** (5/5) |
| **Retrieval Hit Rate (20 Ans.)** | `85.0%` | `85.0%` | `85.0%` |
| **Citation Correctness (20 Ans.)** | `55.0%` (11/20) | `55.0%` (11/20) | `55.0%` (11/20)* |
| **Avg Total Latency** | **`3.58s`** | `3.89s` | `3.83s` |

*\*Note:* Easy-question citation correctness rose `70% → 80%` (fixing `E02`, `E08`, and `D08`), while longer multi-part answers (`D03`, `D05`, `D09`, `D10`) omitted inline page tags, keeping overall citation correctness at `55.0%`. Raw `citation_fix` outputs were re-parsed once after adding quote support for `pdf_page="X"` (no extra LLM re-runs).
