# Failure Analysis — Three Worst Cases & Proposed Fixes

All failures below are drawn directly from the real benchmark logs (`evaluation/baseline_results.json` and `evaluation/improved_results.json`).

---

## Failure #1 — `D04`: Retrieval Miss Leading to Confident Wrong Table Row

- **Question:** *"In the Semester I course table, which course is listed as an audit course with zero credits, and what is the total credit load for Semester I?"*
- **Expected:** `AU-101 IDEA Lab Workshop` (0 credits, audit) and **`18` total credits** — PDF **Page 29**.
- **What Happened:**
  - `500`-token run: Retrieved pages `[15, 16, 18, 30]` (**missed Page 29**). The LLM picked `HSMC-102 Design Thinking` as a 0-credit audit course and claimed total Semester I credits = **`3 credits`** (wrong!).
  - `800`-token run: Again missed Page 29 (`FAIL`, 0/2 fact groups matched; top similarity dropped from `0.5838` → `0.4986`).
- **Why It Happened:**
  1. Dense embeddings (`all-MiniLM-L6-v2`) struggle to distinguish `"Semester I"` from `"Semester V / VI / VII"` inside visually similar flattened credit tables.
  2. Roman numeral `"I"` carries weak semantic signal compared to `"course table"`, `"audit"`, and `"total credits"`.
- **Evidence:** Expected page `29` absent from `retrieved_pages` on **both** runs, even though `30` (Semester V–VII) was retrieved.
- **Proposed Fix:**
  1. **Hybrid Retrieval (BM25 + Dense Vector):** Exact lexical matching on `"Semester I"` + `"audit"` boosts page 29 reliably.
  2. **Table-Aware Chunk Metadata:** Extract table headers (e.g., `section="Semester I"`) using `pymupdf` table detection or Markdown serialization and prepend them to every chunk.
  3. **Tighter Evidence Gate for Table Questions:** When exact requested semester/code is missing from retrieved text, instruct the LLM to refuse rather than substituting another semester's row.

---

## Failure #2 — `E07` & `D01`: Mixed-Page Embedding Dilution (`Evaluation Scheme`)

- **Question (`E07`):** *"What is the weightage of Internal Assessment versus End Semester Exam for Theory courses?"*
- **Expected:** `40%` Internal Assessment, `60%` End Semester Exam — PDF **Page 19**.
- **What Happened:**
  - `E07` failed on **both** `500` and `800` tokens (`ret_hit=False`, retrieved `[20, 84, 196, 198]`). Positively, Qwen3 1.7B **honestly abstained** rather than inventing numbers.
  - `D01` (comparing Theory vs Practical) also missed page 19 on both runs (`ret_hit=False`). On `500` tokens, the keyword grader gave a **lenient partial pass (3/4 groups, missing `60%`)** — an important grader audit catch we report transparently!
- **Why It Happened:** PDF page 19 mixes two unrelated sections: the **3-Week Induction Program** table at the top and **F. Evaluation Scheme (40% / 60%)** at the bottom. Even in a single chunk, `"Induction Program"` dominates the embedding vector, while page 20 mentions `"internal assessment"` in prose and hijacks rank #1.
- **Evidence:** `retrieved_pages` consistently returned page `20` (continuation note) and `84`/`198` (which contain `"40%"`), missing page `19` entirely.
- **Proposed Fix:**
  1. **Heading-Based Semantic Chunking:** Split on section headings (`INDUCTION PROGRAM`, `E. Mandatory Visits`, `F. Evaluation Scheme`) instead of fixed token windows so each policy topic gets its own pure embedding vector.
  2. **Adjacent-Page Expansion (Parent-Child / Window Retrieval):** When page `20` is retrieved with a `"Note: The internal assessment is based on..."` continuation header, automatically pull the tail of page `19`.
  3. **Upgrade Grader Strictness:** Require **100%** of core numeric fact groups (`40%` **and** `60%`) on numeric comparison questions like `D01`.

---

## Failure #3 — `D02`: Printed-vs-PDF Page Offset & Table-of-Contents Citation Trap (Fabricated Page!)

- **Question:** *"List the five micro specializations defined in the curriculum document."*
- **Expected:** Software Engineering, Machine Learning, Distributed and Cloud Systems, HCI, and Advanced Mobile Communications / 5G — PDF **Pages 11, 26**.
- **What Happened:** Both runs answered all 5 specializations **correctly**, but cited **`(Page 168)`** — a page number **not present** in the retrieved chunks `[11, 26, 173]`!
- **Why It Happened:** PDF page 11 is the **Table of Contents**, which literally says: `"Appendix-1: Micro Specializations ... 168 to 179"` (using the document's *printed* footer numbering, which is offset by `−3` from 1-indexed PDF pages!). The small 1.7B model copied `168` out of the text body instead of reading the header `[Page: 11]`.
- **Evidence:** `has_fabricated_page=True` on `D02` in both `baseline_results.json` and `improved_results.json` (the **only** fabricated page citation across all 50 total benchmark executions!).
- **Proposed Fix:**
  1. **Prompt Guard:** Explicitly instruct the LLM: *"Cite ONLY the `PDF_PAGE=X` number shown in the `[Source]` header — never copy page numbers printed inside a Table of Contents."*
  2. **Down-Weight / Tag Table of Contents Chunks:** Detect ToC pages during ingestion (`"Table of Contents"` + dot leaders/page columns) and mark metadata `is_toc=True` so content pages rank higher.
  3. **Deterministic Post-Validation:** Before showing `(Page X)` to the user, verify `X ∈ retrieved_pages` and highlight mismatches automatically in the UI (already partially implemented via the `⚠ Check Page Ref` badge in CampusIQ!).

---

## Additional Honest Observations (Secondary Findings)

- **`D08` Regression at `800` Tokens:** Project credits (`3 / 6 / 6` across Sem VI/VII/VIII on Page 18) were partially right at `500` tokens (swapped VI and VIII) and degraded to an invented equal split **`5 / 5 / 5`** at `800` tokens after similarity dropped from `0.6971` → `0.5213`. Fix: structured Markdown table extraction + small local cross-encoder reranker.
- **Citation Regex Edge Case (`E08`):** On `baseline` `E08`, the model wrote `Page: 20` (with a colon), which our regex `\bpages?\s*(\d+)` missed (`cited_pages=[]` despite citing the exact right page!). Supporting `Page:\s*(\d+)` would raise observed baseline citation accuracy slightly without changing model behavior.
