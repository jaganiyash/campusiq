# Three-Minute Pitch Video Script — CampusIQ

**Target Audience:** University Vice Chancellor or Enterprise CTO  
**Format:** Screen recording + webcam corner (optional), calm confident pace (~130–140 words/minute)  
**Total Runtime:** 3:00

---

## Script with Timestamps

### 0:00–0:25 — Hook & Problem Statement
> "Hello! I'm a third-year B.Tech Computer Science student, and today I'm demonstrating **CampusIQ** — a private, on-device AI assistant built for university documents.
>
> Every semester, students ask thousands of repetitive questions about credits, prerequisites, grading schemes, and academic policies buried inside 200-page PDF handbooks. Searching them manually is slow — and guessing wrong hurts students."

### 0:25–0:55 — Why On-Device AI Matters for Universities
> "The easy shortcut is to upload those PDFs to a cloud AI API. But for a Vice Chancellor or CTO, that creates three real problems:
> 1. **Privacy & governance:** Institutional handbooks, internal circulars, and eventually student records shouldn't leave campus servers.
> 2. **Unpredictable cost:** Cloud token bills grow every time another thousand students ask a question.
> 3. **Hallucinations:** A fluent wrong answer about graduation credits is worse than no answer at all.
>
> **CampusIQ solves this locally** — zero cloud LLM APIs, running an open-source 1.7-billion-parameter model (`Qwen3 1.7B`) right on an everyday **8 GB MacBook Air M3**."

### 0:55–1:45 — Live Product Demo
*(Screen action: Open CampusIQ `Home / Chat` page with the 218-page AICTE UG CSE Curriculum already indexed.)*

> "Here is CampusIQ. On the left, our **Local Privacy badge** shows Ollama running strictly on `127.0.0.1` alongside our live memory footprint.
>
> *(Type or click: "How many total credits are proposed for the four-year B.Tech in Computer Science?")*  
> Within about **3 seconds**, CampusIQ answers: **163 credits** — and right beside it, you can inspect the **exact supporting passage and PDF page 15**, plus a qualitative evidence indicator so users know how strongly the document backs the answer.
>
> Now watch what happens when I ask something that is **not** in the document:  
> *(Click: "What is the tuition fee for B.Tech students?")*  
> Instead of making up a number, CampusIQ **refuses to guess** and tells me the information could not be found in the uploaded PDF."

### 1:45–2:20 — Real Benchmarks & Honest Experimentation
*(Screen action: Switch to `Evaluation` page showing Baseline 500 vs Experiment 800 table and charts.)*

> "We didn't stop at a demo — we measured it on **25 test questions**: 10 easy, 10 difficult, and 5 unanswerable trap questions.
>
> On our baseline (`500`-token chunks):
> - **92% answer accuracy** (23 of 25),
> - **100% abstention** on all 5 unanswerable questions,
> - **3.58 seconds** average response time with **8.9 millisecond** retrieval,
> - and only **~2.1 GB combined memory** inside an 8 GB laptop.
>
> Then we tested changing **one variable** — increasing chunk size to `800` tokens. Honestly? Accuracy **dropped to 84%** and latency rose slightly, because larger chunks mixed unrelated sections on dense syllabus pages. So we kept `500` tokens and documented the three worst failures — including Table-of-Contents page offset traps — with concrete fixes like hybrid search and table-aware parsing."

### 2:20–2:50 — University Impact & Fit
> "For a university, CampusIQ turns static PDFs into a trustworthy, auditable campus assistant — running on existing lab workstations, keeping institutional data on-premise, and giving leadership transparent evaluation metrics rather than a black box.
>
> It also fits naturally into modern AI-enabled campus ecosystems like AI Centres of Excellence using on-device Small Language Models."

### 2:50–3:00 — Close
> "Private. Local. Cited. Measured.  
> That's **CampusIQ** — your university knowledge assistant. Thank you for watching!"

---

## Demo Recording Checklist
- [ ] Start Ollama (`ollama serve`) and confirm `● LLM Ready` (`qwen3:1.7b`) in sidebar.
- [ ] Launch via `./run.sh` and open `http://127.0.0.1:8501`.
- [ ] Ask 1 answerable question (`163 credits` → Page 15) and expand supporting source panel.
- [ ] Ask 1 unanswerable question (`tuition fee`) and show the abstention guard.
- [ ] Flash `Analytics Dashboard` and `Evaluation` comparison chart briefly.
- [ ] Record in quiet room at 1080p; trim dead pauses to hit **2:55–3:05**.

---

## Likely Follow-Up Questions & Concise Answers

1. **"If it's 100% local, did you use the internet at all?"**  
   Only once during setup to install Python packages, download Ollama, and cache the two open-source models (`qwen3:1.7b` and `all-MiniLM-L6-v2`). After that, every query, embedding, search, and export runs on `127.0.0.1` with zero external calls.
2. **"Why didn't you just use GPT-4 or Gemini?"**  
   The assignment requires `<4B` local open-source inference with zero paid APIs — and more importantly, universities care deeply about data residency, offline resilience, and predictable per-campus cost.
3. **"Can a 1.7B model handle complex tables?"**  
   Not perfectly! Our evaluation caught a table-row swap (`D08`) and a missed Semester I table (`D04`). That's why our roadmap pairs small models with structured Markdown table extraction and BM25 hybrid retrieval instead of just throwing larger chunks at them.
4. **"Why did `800`-token chunks perform worse than `500`?"**  
   Because mixed-topic syllabus pages diluted the embedding vectors and added irrelevant prompt noise for a 1.7B model. Measuring proved our intuition wrong, so we kept `500` tokens.
5. **"Is `Strong / Moderate / Insufficient` a confidence percentage?"**  
   No — we explicitly label it as a **heuristic cosine-similarity indicator**, not a calibrated probability.
6. **"How does CampusIQ scale to 10,000 students?"**  
   For campus scale, universities would deploy a shared on-premise GPU server (e.g., inside an AI CoE lab) running quantized open-source models with vLLM/Ollama behind SSO and role-based document collections, while keeping all data strictly inside the campus network.
7. **"What does the `55%` citation correctness mean?"**  
   It means 11/20 answerable answers passed our strict automated check (zero fabricated pages + cited expected PDF page). Most misses came from the model copying *printed* page numbers or citing a neighboring page, plus one `Page: 20` colon format edge case. Fixing PDF-vs-printed page labeling directly addresses that.
8. **"How could you verify this works offline?"**  
   Turn off Wi-Fi after setup, run `./run.sh`, and ask a question — PDF extraction, `all-MiniLM-L6-v2` (`local_files_only=True`), ChromaDB, and Ollama (`127.0.0.1:11434`) continue working identically.
