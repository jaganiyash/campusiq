# 15 Technical Interview Questions & Answers (CampusIQ)

Tailored specifically to the **actual CampusIQ implementation**, metrics, failures, and design decisions — written in clear, confident, beginner-friendly language for internship interviews.

---

### 1. *RAG:* Why did you use RAG instead of fine-tuning `qwen3:1.7b` on the AICTE curriculum?
Fine-tuning bakes static text into model weights, is expensive to update when a university releases a new syllabus PDF, and still struggles to return exact page citations or abstain cleanly. **RAG** separates knowledge from reasoning: updating a PDF takes **~6 seconds** of local re-indexing, every answer points to an exact retrieved passage, and we can inspect whether errors came from retrieval vs generation.

### 2. *Embeddings:* How does `all-MiniLM-L6-v2` work inside CampusIQ, and why did you pin it to CPU?
It converts each text chunk and each user question into a **384-dimensional L2-normalized vector** where semantically similar passages lie close together (measured by cosine similarity). Pinning it to CPU (~90 MB model) runs a query embedding in **<10 ms** and leaves Apple Silicon unified memory completely free for Ollama (`qwen3:1.7b`, ~1.9 GB RSS) on an **8 GB MacBook Air M3**.

### 3. *Chunking:* Why did `chunk_size=500` outperform `chunk_size=800` in your experiment?
On our 218-page PDF, many pages mix unrelated topics (e.g., Induction Program + Evaluation Scheme) or compact credit tables. Increasing chunks from `500` to `800` tokens diluted the embedding vectors and stuffed more distracting text into the small `1.7B` model prompt — dropping overall accuracy from **92% to 84%**, difficult accuracy from **90% to 70%**, and raising latency from **3.58s to 3.89s**.

### 4. *Chunking & Citations:* Why do your chunks never cross PDF page boundaries?
Because cross-page chunking blurs provenance — if a passage spans pages 15 and 16, it is harder to prove which single page supports a specific fact. Keeping every chunk strictly inside one PDF page guarantees accurate `page_number` and `printed_page` metadata for every citation.

### 5. *Vector Database:* Why ChromaDB with cosine distance instead of FAISS or a cloud vector DB?
Cloud vector DBs (e.g., Pinecone) break the local-privacy requirement. **ChromaDB** runs persistently on disk (`data/chroma_db/`) with zero separate server process, stores both vectors and flat metadata (`page_number`, `printed_page`, `doc_id`), supports filtered deletion/re-indexing by `doc_id`, and disables telemetry via `Settings(anonymized_telemetry=False)`. Cosine distance works naturally with L2-normalized embeddings.

### 6. *Local Inference / Ollama:* What parameters matter most when running `qwen3:1.7b` locally on 8 GB RAM?
Three settings made it fast and stable:
1. **`Q4_K_M` quantization (~1.4 GB)** instead of FP16 (~3.4+ GB).
2. **`think: false`** — Qwen3 enables thinking traces by default; disabling them for grounded RAG QA cuts latency down to **~3.5s/query** and avoids verbose reasoning leaking into user answers.
3. **`num_ctx: 4096` & `temperature: 0.1`** — caps KV-cache memory pressure while keeping factual answers deterministic.

### 7. *Model Verification:* Why does `qwen3:1.7b` show `2.0B` inside `ollama show`?
Hugging Face reports **1.7B total parameters** (1.4B non-embedding) assuming standard tied weights, whereas Ollama's GGUF tensor inspection reports **2.0B** including separate input/output tensor counts. We documented both figures honestly — either way, it is roughly half the 4B assignment limit.

### 8. *Hallucinations:* How does CampusIQ prevent fabricated answers on unanswerable questions?
We use a **two-layer guard**:
1. **Pre-LLM retrieval gate:** If the top retrieved passage has cosine similarity `< 0.28`, CampusIQ refuses immediately without calling the LLM.
2. **Strict grounded prompt + post-check:** Instructs Qwen3 to state clearly when context is insufficient, followed by `detect_abstention()` and `check_citation_support()` which flags any page number missing from retrieved sources. This achieved **100% abstention (5/5)** on our unanswerable test set.

### 9. *Citations:* Explain the difference between PDF page numbers and printed page numbers — and how you fixed it.
In the AICTE PDF, cover and preface pages shift numbering by **3 pages** (e.g., PDF page `15` prints `12` in the header). Earlier, the LLM cited a printed page number from the Table of Contents (`168`) or bled into the next chunk's header. We fixed this by (a) detecting and storing `printed_page` on `199/216` pages during ingestion, (b) wrapping every chunk in matching `<SOURCE id="..." pdf_page="..." printed_page="..."> ... </SOURCE>` tags, (c) upgrading `extract_cited_pages()` to parse `Page: 20` colons and `Source N` references, and (d) transparently mapping retrieved printed pages back to PDF pages while still flagging unrelated fabricated pages.

### 10. *Evaluation:* Why did you separate answer accuracy, retrieval hit rate, citation correctness, and abstention?
Because an overall "accuracy" number hides failure modes. For example, on `D02` the answer was factually **correct** (all 5 micro specializations) while the **citation was fabricated** (`Page 168`). Conversely, on `E07` retrieval **missed** page 19, yet the model behaved **safely** by abstaining instead of hallucinating. Separating all four dimensions tells you *which* layer to fix.

### 11. *Evaluation Honesty:* Did your automated keyword grader have any blind spots?
Yes — and we audited it explicitly. On `baseline` `D01`, the grader gave a lenient pass (`3/4` groups, missing `60%`) even though retrieval missed page 19. On `baseline` `D05`, the concluding sentence wrongly named `"Reference Mode"` even though item 4 contained `"Fully online"`. For production, I would add an **exact numeric-pair check** and periodic **human rubric audits** on 20–30% of samples.

### 12. *Failure Modes:* Why did `D04` (`Semester I` credit table) fail even with good embeddings?
Dense embeddings (`all-MiniLM-L6-v2`) struggle with short disambiguating tokens like Roman numeral `"I"` vs `"V/VI/VII"` across visually identical flattened tables. Fixing it requires **hybrid retrieval (BM25 + dense vectors)** plus table-aware Markdown serialization carrying the table header (`Semester I`) on every row/chunk.

### 13. *Privacy:* What exactly stays offline, and what requires internet?
**One-time setup only** requires internet (installing Python packages, Ollama, pulling `qwen3:1.7b`, caching `all-MiniLM-L6-v2` and `tiktoken`). **Runtime is 100% local:** PDF extraction, CPU embeddings (`local_files_only=True` first), ChromaDB disk storage, Ollama inference (`127.0.0.1:11434`), JSONL logging, and exports. You can turn off Wi-Fi and verify every query still works.

### 14. *Memory & Performance:* Why do you report Python App RSS and Ollama RSS separately?
Because Ollama runs in a separate OS daemon process (`ollama` / `ollama_llama_server`) that actually holds the quantized model weights (~1.8–2.0 GB). Reporting only the Python app's RSS (`~170 MB`) would be misleading. Tracking both via `psutil` shows the honest total footprint (~2.1 GB on an 8 GB MacBook Air M3).

### 15. *Scaling to a University:* How would you evolve CampusIQ for 10,000+ students?
CampusIQ is an edge single-laptop prototype. For campus scale, I would deploy a shared **on-premise GPU server** inside the university's AI CoE / data center running quantized open-source models behind **vLLM** (continuous batching), add **role-based access control** (public syllabus vs faculty-only policies), implement **hybrid BM25 + dense retrieval with a local cross-encoder reranker**, and run automated regression evals whenever new PDFs are uploaded.
