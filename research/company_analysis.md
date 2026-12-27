# Company Analysis: Reducate.ai & Planto.ai

> **Sources & Integrity Note:** All facts below are drawn strictly from publicly accessible pages on `https://reducate.ai/`, `https://planto.ai/`, and public web search snippets accessed on December 27, 2026. No internal strategies, partnerships, customer counts, or unreleased features are invented or claimed.

---

## 1. Reducate.ai

- **Website:** https://reducate.ai/
- **Public Positioning:** An AI-powered education and technology platform focused on transforming schools, universities, and corporate campuses into future-ready digital hubs. Public pages note founding leadership by IIT and IIM alumni.
- **Publicly Described Products & Divisions:**
  - **Campus AI Assistants & Humanoids:** *Iraaj* — described publicly as a campus humanoid that answers student queries, gives directions, and manages campus-related information alongside AI monitoring.
  - **Specialized AI Assistants:** *Pratham AI* (school/university integration) and *Padmaa* (AI career coach).
  - **Virtual Labs & Smart Classrooms:** *Avyuktaa* virtual lab environments and smart classroom content for hands-on learning.
  - **Next-Gen Academic Programs:** *Coding Jr* (school-level coding aligned with NEP guidelines) and *Coding Pro* (college/professional technical curricula covering CSE, AI, Data Science, and IT).
  - **Credentials:** Blockchain-protected student certifications designed for verification and sharing (e.g., LinkedIn).
- **Target Customers:** Schools, engineering colleges, private universities, and corporate learning teams.
- **Educational Use Cases:** AI-assisted academic programs, virtual lab delivery, student query handling, career coaching, automated evaluations, and verifiable credentials.

---

## 2. Planto.ai

- **Website:** https://planto.ai/
- **Public Positioning:** Develops enterprise AI and agentic operating systems, extending its stack into higher-education **AI Centres of Excellence (CoE)** for universities.
- **Publicly Described Products & Initiatives:**
  - **AI Centres of Excellence (CoE) for Universities:** A structured roadmap (publicly describing collaboration with **HP**) that transforms traditional college computer labs into AI innovation hubs.
  - **On-Device & Governed Compute:** Public pages highlight running localized Small Language Models (SLMs) on-device (e.g., Z by HP workstations) so institutional and student data stays private and local.
  - **Platform Stack:** *PlantoOS*, *Medhara Substrate*, *Vani*, *Planto Studio*, and *Agentic Terminals* supporting a multi-year student journey from foundational digital literacy and virtual labs to agentic development and thesis research.
- **Target Customers:** Enterprises, higher-education institutions, engineering colleges, and university leadership setting up AI CoEs.
- **Public Connection Note:** Public pages list shared leadership across Reducate.ai / Coding Pro and Planto.ai (Sumit Bhat and Vikas Shukla).

---

## 3. Why Local / On-Device AI Matters to Both Companies

1. **Data Sovereignty & Compliance:** Universities store sensitive academic regulations, internal handbooks, exam blueprints, research drafts, and student records. Sending them to third-party cloud LLM APIs introduces vendor lock-in, policy risk, and data-residency concerns.
2. **Predictable Marginal Cost:** Cloud token-based APIs scale linearly with student queries. A campus with 10,000+ students asking daily curriculum questions can run local SLMs on existing lab/workstation hardware at predictable infrastructure cost.
3. **Offline & Low-Connectivity Resilience:** Local RAG pipelines keep working during campus network outages or restricted lab exams once models are cached.
4. **Transparency & Trust:** Academic decision-makers (Vice Chancellors, Deans, Registrars) require verifiable citations, not fluent guesses.

---

## 4. How CampusIQ Complements Their Publicly Described Products

| Reducate.ai / Planto.ai Capability (Public) | How CampusIQ Complements It |
|---|---|
| **On-device SLM labs (Planto AI CoE)** | Demonstrates a clean, lightweight reference implementation of a `<4B` local SLM (`qwen3:1.7b`) running comfortably even on an **8 GB consumer laptop** (MacBook Air M3). |
| **Student query handling (e.g., *Iraaj*, *Pratham AI*)** | Adds a **strict page-cited RAG engine** with no-answer gating, evidence indicators, and side-by-side passage verification to reduce hallucinations on official policy/syllabus queries. |
| **Curriculum delivery (*Coding Pro* / NEP programs)** | Uses official AICTE curriculum PDFs (219 pages) as its live knowledge base, showing how student Q&A maps directly to approved syllabi and credit structures. |
| **Evaluation & Governance (*PlantoOS* focus)** | Includes a **reproducible 25-question benchmark**, controlled chunk-size experiment (`500` vs `800` tokens), separate app/Ollama RAM tracking, and honest failure analysis. |

---

## 5. Sources

- Reducate.ai main site: https://reducate.ai/
- Planto.ai main site: https://planto.ai/
- Coding Pro overview: https://codingpro.online/
