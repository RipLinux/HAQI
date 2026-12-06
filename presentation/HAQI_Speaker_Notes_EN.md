# HAQI — Full English Speaker Notes (40-Minute Defense / 30 Slides)

> **Total Planned Duration:** 40 minutes (35 minutes technical presentation + 5 minutes live Azure demonstration on Slides 26–27), followed by committee Q&A.
> **Note:** Slide timing guidance is maintained strictly here and in the PowerPoint Notes pane — no timing labels appear visibly on the slides.

---

## Section 1: Overview, Team & Problem (Slides 1–7 | 8 min)

### Slide 1 — Cover (1 min | 00:00–01:00)
"Good afternoon, members of the committee. Today we present **HAQI**, an AI-powered Egyptian government services assistant built on a **Verified-Evidence-Only Retrieval-Augmented Generation (RAG)** architecture and deployed live on Microsoft Azure. From the outset, we emphasize that HAQI is an independent academic and engineering project grounded exclusively in official Egyptian `.gov.eg` portals — it is not an official government website."

### Slide 2 — Team & Responsibilities (1 min | 01:00–02:00)
"HAQI was delivered through full-stack collaboration across six roles: **Hassan Ali** (AI Architecture & RAG Lead), **Mohamed Hussein** (Data Collection & Knowledge Base), **Ahmed Rabie** (Arabic NLP), **Anas** (Retrieval & Infrastructure), **Heba** (Frontend & User Experience), and **Maha** (Backend & Database)."

### Slide 3 — Presentation Agenda (1 min | 02:00–03:00)
"Over the next 40 minutes we will cover eight structured topics: the citizen problem, our verified 151-source knowledge base and rejected-source cleanup, Arabic NLP and hybrid retrieval, GPT-4.1-mini and hallucination prevention, system architecture and PostgreSQL/pgvector, Entra ID security and Azure cloud CI/CD, live benchmarks and a 5-minute Azure demo, and finally our transparent limitations and Phase 2 roadmap."

### Slide 4 — Project Overview: What Is HAQI? (1 min | 03:00–04:00)
"HAQI bridges Egyptian citizens and official public-service procedures. A citizen asks a question in everyday Egyptian Arabic or Modern Standard Arabic; HAQI retrieves verified official `.gov.eg` passages and returns a clear, cited response `[E#]` — or abstains safely when official evidence is missing."

### Slide 5 — Problem Definition (1.5 min | 04:00–05:30)
"Citizens face six recurring barriers: fragmented portals and PDFs, formal statutory wording, time-consuming manual search, uncertainty over which authority owns a service, outdated unofficial blogs with wrong fees, and the severe hallucination risk of general-purpose AI chatbots."

### Slide 6 — Why Existing Approaches Are Not Enough (1 min | 05:30–06:30)
"Traditional search returns unvetted links; static FAQs are rigid; general chatbots guess confidently when they lack facts. HAQI enforces one core engineering principle: **honest Safe Abstention is always preferable to a confident, hallucinated government procedure**."

### Slide 7 — Objectives, Target Users & Delivered Value (1.5 min | 06:30–08:00)
"Our platform serves three groups: Egyptian citizens seeking anonymous, cited guidance; reviewers and administrators governing sources via `/review` protected by Microsoft Entra ID; and evaluators requiring reproducible metrics. In production, HAQI delivers 151 verified official documents, 2.23 s fresh warm latency, 100/100 evaluation accuracy, and 10/10 concurrency with zero errors."

---

## Section 2: Official Knowledge Base & Source Governance (Slides 8–10 | 4 min)

### Slide 8 — Official Knowledge Base: 8 Authorities & 151 Sources (1.5 min | 08:00–09:30)
"Our live Azure PostgreSQL catalog indexes **151 verified `.gov.eg` documents** across **8 Egyptian government authorities**: Digital Egypt (`khadamatmisr`), Ministry of Interior (`moi`), Ministry of Social Solidarity (`moss`), National Organization for Social Insurance (`nosi`), Cairo Governorate (`cairo`), Ministry of Labour (`mol`), Egyptian Tax Authority (`eta`), and Consumer Protection Agency (`cpa`)."

### Slide 9 — Rejected Source Cleanup & Verified Replacements (1.5 min | 09:30–11:00)
"Five legacy records (`CSO-NID-2025-V3`, `CSO-CERT-2025-V2`, `MOSS-PENSION-2025-V2`, `MOL-EMPLOYMENT-CERTIFICATE-2026`, and `NOSI-INSURANCE-PERIODS`) were superseded, duplicated, or gated behind personal citizen login. We completely excluded all five from `/sources`, public APIs, public counts, and RAG retrieval, replaced them with verified public official alternatives (such as 6 `KM-NID-*` and 5 `KM-BIRTH/FAMILY/MARRIAGE/DEATH` sources on `khadamatmisr.gov.eg`, `MOL-QA-GUIDE-PDF` on `labour.gov.eg`, and 8 public `NOSI` procedural guides without bypassing personal login), and preserved the full audit trail under `GET /api/v1/admin/documents`."

### Slide 10 — Ingestion & Preprocessing Pipeline (1 min | 11:00–12:00)
"Every candidate document passes `.gov.eg` allowlist and SSRF validation, HTML/PDF extraction with login-wall detection, SHA-256 content versioning, Arabic chunking (240 active chunks), 384-dim INT8 ONNX E5 embedding (234 active vectors), and human review before entering retrieval. Current approvals transparently carry a provisional MVP acceptance marker pending formal legal sign-off."

---

## Section 3: Arabic NLP, Hybrid Retrieval & RAG Safety (Slides 11–17 | 10.5 min)

### Slide 11 — Arabic NLP & Egyptian Colloquial Understanding (1.5 min | 12:00–13:30)
"Citizens rarely type formal legal titles. Our Arabic pipeline normalizes Alef, Teh Marbuta, Yeh, and diacritics, and expands common Egyptian colloquial phrases — such as lost ID replacement, passport renewal, computerized birth certificate, and consumer complaints — into canonical official terminology."

### Slide 12 — Embeddings & Vector Search (1.5 min | 13:30–15:00)
"We quantized `intfloat/multilingual-e5-small` to a `118 MB` INT8 ONNX model baked directly into the backend container (`384`-dim vectors, zero external embedding API cost, and full query privacy), paired with `PostgreSQL 16 + pgvector 0.8.7` cosine similarity search."

### Slide 13 — BM25 & Hybrid Retrieval with RRF (1.5 min | 15:00–16:30)
"`RETRIEVAL_MODE=hybrid` fuses BM25 lexical precision with E5 semantic recall via Reciprocal Rank Fusion (RRF) and strict `chunk_matches_intent_authority` routing in `210–250 ms` total."

### Slide 14 — Conversational Continuity & Ambiguity Handling (1.5 min | 16:30–18:00)
"HAQI resolves elliptical multi-turn follow-ups ('And what documents are required?') using anonymous session context while bypassing single-turn public cache (`15/15` pass), and clarifies ambiguous queries (`10/10` pass) rather than guessing."

### Slide 15 — Complete RAG & Evidence Validation Pipeline (1.5 min | 18:00–19:30)
"Our 8-stage pipeline enforces `_is_verified_active_source` before generation, streams tokens via SSE (`/api/v1/chat/stream`), and runs `EvidenceValidator` post-generation on every factual sentence."

### Slide 16 — LLM Selection & GPT-4.1-mini Integration (1.5 min | 19:30–21:00)
"Upgrading production from CPU-bound `qwen3.5:2b-q4_K_M` (`12.15 s` direct mean, `14.69 s` E2E) to Azure AI **`gpt-4.1-mini`** cut direct inference to `1.64 s` (`7.4x` faster, `71.3 tok/s`) and live E2E latency to `2.23 s` with `12/12` direct browser passes, while keeping Ollama deployed at `minReplicas: 0` (`$0` idle) for zero vendor lock-in."

### Slide 17 — Citation Generation & Hallucination Prevention (1.5 min | 21:00–22:30)
"Four layers work together: evidence-only prompts, numeric/fee grounding guards prohibiting invented fees or 'free' claims, inline `[E#]` clickable `.gov.eg` citations, and Safe Abstention (`15/15` pass on out-of-scope queries)."

---

## Section 4: System Architecture, Database, Security & Cloud (Slides 18–23 | 9 min)

### Slide 18 — Full System Architecture (1.5 min | 22:30–24:00)
"The deployed system integrates the React + Vite RTL SPA, FastAPI modular monolith (`29` routes + SSE), hybrid BM25/ONNX-E5 retriever, Azure AI `gpt-4.1-mini`, PostgreSQL + `pgvector`, Key Vault, and Microsoft Entra ID."

### Slide 19 — Delivered Technology Stack (1.5 min | 24:00–25:30)
"Every layer that began as a prototype is now live in production release `3ec68e0` on Microsoft Azure."

### Slide 20 — Database Design (1.5 min | 25:30–27:00)
"`13` tables and `41` indexes (`Alembic 9e2f4a7c8b10`) unify relational governance and `pgvector` search in one atomic transactional store, keeping rejected audit records isolated behind `/api/v1/admin/documents`."

### Slide 21 — Security, Privacy & Microsoft Entra ID (1.5 min | 27:00–28:30)
"Production administration at `/review` uses **`ADMIN_AUTH_MODE=oidc`** via Microsoft Entra ID (`HAQI-Demo-Backend`) with server-verified `HAQI.Admin` and `HAQI.Reviewer` roles — **no shared administrator key is required in production**. Runtime secrets live in Azure Key Vault (`kv-haqi-demo-grjjly`), and citizens remain completely anonymous."

### Slide 22 — Azure Cloud Infrastructure & Cost Optimization (1.5 min | 28:30–30:00)
"Deployed in `rg-haqi-demo-frc` (`francecentral`) with PostgreSQL in `spaincentral`, estimated monthly cost dropped from `~$35–$48/month` to `~$22–$25/month` under Azure for Students."

### Slide 23 — CI/CD & GitHub OIDC (1.5 min | 30:00–31:30)
"GitHub Actions enforces `286` pytest tests, `ruff`, and Vite builds on every push (`3ec68e0` CI run `47658407163` = `success`), while `azure-deploy.yml` uses passwordless GitHub OIDC and immutable SHA-tagged images."

---

## Section 5: Benchmarks, Evaluation, Live Demo & Conclusion (Slides 24–30 | 8.5 min)

### Slide 24 — Performance & Concurrency Benchmarks (1.5 min | 31:30–33:00)
"Hybrid retrieval takes `210–250 ms`, fresh warm E2E takes `2.23 s`, cached queries take `0.96 s`, and live load testing passed `10/10` concurrent users with `0%` error (`P50 = 2.84 s`, `P95 = 4.70 s`)."

### Slide 25 — Testing & 100-Question Evaluation (1.5 min | 33:00–34:30)
"HAQI achieved `100/100` across supported, multi-turn, ambiguous, out-of-scope, and adversarial categories, backed by `286` pytest tests and live Playwright desktop + mobile checks."

### Slides 26–27 — Live Demo & Production Screenshots (4.5 min | 34:30–39:00)
"We now switch to the live Azure browser to execute the 5-step demonstration (detailed in `HAQI_Demo_Script_EN.md`), with Slide 27 providing verified live Playwright screenshots as visual evidence and offline backup."

### Slides 28–30 — Limitations, Future Work & Conclusion (1 min | 39:00–40:00)
"We close transparently with our four current boundaries (provisional MVP legal sign-off, informational-only scope, 8-authority text-only scope, and cold-start/in-process cache), our Phase 2 roadmap (automated weekly SHA-256 freshness monitoring, expanded ministries, Egyptian Arabic voice, and Redis), and open the floor to the committee's questions."
