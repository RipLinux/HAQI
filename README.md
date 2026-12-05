<div align="center">

# ⚖️ HAQI | حقي

### المساعد الذكي للخدمات الحكومية والحقوق العامة

**An Arabic-First CivicTech Assistant for Government Services & Public Rights**

<p dir="rtl">
اعرف حقك، افهم الإجراءات، وخد خطوتك الجاية بثقة.
</p>

*Know Your Rights. Understand the Process. Take Your Next Step with Confidence.*

[![Status](https://img.shields.io/badge/Status-Frontend_Prototype-00827D?style=for-the-badge)](#project-status)
[![Language](https://img.shields.io/badge/Language-Arabic_First-11273A?style=for-the-badge)](#overview)
[![Backend](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](#technology-stack)
[![Retrieval](https://img.shields.io/badge/RAG-Hybrid_Retrieval-DAAB53?style=for-the-badge)](#system-architecture)
[![License](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)

[📘 Team Handbook (دليل الفريق)](docs/team-handbook/README.md) · [🌐 Live Prototype](https://id-preview--793892ff-e93e-447c-8617-5e5961150442.lovable.app) · [🏗️ Architecture](#system-architecture) · [🧰 Tech Stack](#technology-stack) · [🚀 Setup](#getting-started)

</div>

---

<a id="overview"></a>
## 📌 Overview | نظرة عامة

<div dir="rtl" align="right">

**حقي (HAQI)** هو مشروع تكنولوجيا مدنية (CivicTech) يوظّف الذكاء الاصطناعي ومعالجة اللغة الطبيعية العربية لتسهيل وصول المواطنين إلى المعلومات الإجرائية المتعلقة بالخدمات الحكومية والحقوق العامة.

يركّز المشروع على تقديم معلومات مستندة إلى الوثائق والمصادر الرسمية المنشورة، مع توضيح مصدر المعلومة والخطوات التالية بدلًا من تقديم إجابات عامة غير موثقة.

</div>

The system is designed around three principles:

| Principle | Description |
|---|---|
| **Understand** | Understand Modern Standard Arabic and Egyptian Arabic, identify the user's intent, and ask follow-up questions when essential context is missing. |
| **Verify** | Retrieve supporting passages using hybrid search, rerank the results, and abstain when the available evidence is insufficient or conflicting. |
| **Guide** | Turn complex procedures into clear steps, document checklists, and links to the relevant official sources. |

<a id="project-status"></a>
## 🚦 Project Status | حالة المشروع

> **Current stage: Local single-machine MVP (FastAPI + PostgreSQL/pgvector + React/Vite RTL UI + local Ollama `qwen3.5:2b-q4_K_M`). Not production-ready.**

| Component | Current status | Notes |
|---|---|---|
| Arabic RTL frontend (`frontend/`) | 🟢 Active local React + TypeScript + Vite app | Connects to local FastAPI `/api/v1` via Vite proxy (`http://localhost:5173`). Includes citizen chat (`/assistant`) and admin review & LLM monitoring panel (`/review`). |
| Backend API (`backend/main.py`) | 🟢 Active local FastAPI service | Serves chat, anonymous HttpOnly cookie sessions, official authority/document registry, secure HTTPS ingestion, review audit events, and admin LLM diagnostics. |
| Knowledge base & RAG | 🟢 Verified-only PostgreSQL + pgvector + Official Web Search | Supports `RETRIEVAL_MODE=bm25` and `RETRIEVAL_MODE=hybrid` (BM25 + `intfloat/multilingual-e5-small` via RRF), modular `OfficialGovernmentSearchService` (restricted strictly to active registered `.gov.eg` authorities via sitemaps or optional search API), strict per-sentence `[E#]` citation validation, claim-slot evidence-only missing-fact detection, and safe abstention. |
| Local LLM (`LLM_MODE=local`) | 🟢 Tested with `qwen3.5:2b-q4_K_M` | Runs locally via Ollama (`http://127.0.0.1:11434`) using native `/api/chat` with bounded `LLM_CONTEXT_LENGTH=4096` and `think: false`. Zero API key required; zero external fallback. |
| Production readiness | 🔴 Not ready | Individual admin authentication, final human/institutional source verification, broader official government source coverage, and stronger small-model citation consistency remain open. |

<div dir="rtl" align="right">

**جرّب النموذج الأولي:** [فتح واجهة حقي على Lovable](https://id-preview--793892ff-e93e-447c-8617-5e5961150442.lovable.app)

الرابط يعرض تجربة الواجهة العربية واتجاه الكتابة من اليمين إلى اليسار (RTL). المحادثة في النسخة الحالية تجريبية، ولا تتصل بقاعدة بيانات حكومية أو بمحرك RAG فعلي.

</div>

The Lovable link is a frontend-only prototype; it remains simulated and is not connected to this repository's backend.

### ⚠️ Important Disclaimer | إخلاء مسؤولية

<div dir="rtl" align="right">

- الأمثلة الإجرائية والرسوم والمدد الزمنية المعروضة في النموذج الأولي هي **محتوى توضيحي غير متحقق منه قانونيًا**.
- يهدف المشروع إلى تقديم إرشاد إجرائي عام، ولا يُعد جهة حكومية أو بديلًا عن الاستشارة القانونية.
- يجب الرجوع إلى الجهة الحكومية المختصة والمصادر الرسمية للتحقق من أحدث المتطلبات والرسوم والمواعيد قبل اتخاذ أي إجراء.

</div>

## ✨ Core Capabilities | الوظائف المستهدفة

The following capabilities describe the intended system design; they should not be interpreted as a statement that every feature is already implemented.

- **Arabic query understanding:** Handle Arabic and Egyptian dialect input, normalize text, and classify user intent.
- **Clarification:** Ask focused follow-up questions when the user's request lacks necessary details.
- **Hybrid evidence retrieval:** Combine semantic vector search with BM25 lexical search.
- **Reranking:** Reorder retrieved passages with a cross-encoder to improve evidence relevance.
- **Evidence-grounded answers:** Generate structured responses from retrieved official material and attach source references.
- **Safe abstention:** Avoid making unsupported claims when evidence is missing, outdated, or contradictory.
- **Practical guidance:** Present ordered steps and document checklists where the source material supports them.

<a id="system-architecture"></a>
## 🏗️ System Architecture | المعمارية التقنية

The proposed request flow is illustrated below:

```mermaid
flowchart TD
    User([Citizen: Arabic / Egyptian Arabic question]) --> UI[Frontend: React + TypeScript + RTL]
    UI --> API[Backend API: Python + FastAPI]

    subgraph NLP[Arabic NLP and Query Understanding]
        API --> Norm[Text normalization and dialect handling]
        Norm --> Intent[Intent classification and NER]
        Intent --> Clarify{Is the context complete?}
        Clarify -- No --> AskUser[Ask a clarification question]
        Clarify -- Yes --> Rewrite[Query rewriting]
    end

    subgraph Retrieval[Hybrid Retrieval]
        Rewrite --> Dense[Dense vector search: PostgreSQL + pgvector]
        Rewrite --> Sparse[Lexical search: BM25]
        Rewrite --> Filter[Verified-only metadata filtering]
        Dense --> Fusion[Result fusion: RRF]
        Sparse --> Fusion
        Filter --> Fusion
        Fusion --> Rerank[Intent & relevance reranking]
    end

    subgraph Validation[Evidence Validation and Safety Gate]
        Rerank --> Gate{Sufficient and consistent evidence?}
        Gate -- No --> Abstain[Safe abstention / Human review]
        Gate -- Yes --> LLM[Grounded LLM generation]
    end

    LLM --> Output[Structured answer + checklist + official references]
    AskUser --> UI
    Abstain --> UI
    Output --> UI
```

## 🗂️ Repository Structure | هيكل المستودع

The repository is intended to separate the frontend, backend, document-processing pipeline, and evaluation assets.

```text
haqi-civictech-ai/
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── compose.yaml
│
├── docs/
│   ├── HAQI_Full_Documentation.pdf
│   ├── HAQI_Presentation_Slides.pdf
│   └── architecture/
│
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   └── src/
│       ├── components/
│       ├── pages/
│       └── styles/
│
├── backend/
│   ├── pyproject.toml
│   ├── uv.lock
│   └── app/
│       ├── main.py
│       ├── core/
│       ├── schemas/
│       ├── nlp/
│       ├── retrieval/
│       ├── validation/
│       └── api/
│
├── data_pipeline/
│   ├── extractors/
│   ├── chunking/
│   └── seed_sample/
│
└── evaluation/
    ├── benchmark_dataset_schema.json
    └── metrics/
```

<div dir="rtl" align="right">

> **ملاحظة:** الهيكل أعلاه هو الهيكل المستهدف/الموصوف للمشروع. قد تختلف الملفات الموجودة فعليًا في المستودع حسب مرحلة التطوير الحالية.

</div>

<a id="technology-stack"></a>
## 🧰 Technology Stack | الحزمة التقنية

| Layer | Technology | Intended role |
|---|---|---|
| Frontend | React, TypeScript, Tailwind CSS | Responsive Arabic RTL user interface. |
| Backend API | Python 3.11+, FastAPI, Pydantic | API endpoints, request handling, and data validation. |
| Arabic NLP & AI | Transformers, Arabic sentence embeddings, LLM APIs | Text normalization, intent classification, query rewriting, and grounded generation. |
| Vector retrieval | PostgreSQL + pgvector | Dense semantic retrieval over document chunks. |
| Lexical retrieval | BM25 | Keyword-based retrieval to complement semantic search. |
| Reranking | Cross-Encoder | Relevance reranking of retrieved passages. |
| Relational database | PostgreSQL | Store source records, service information, citations, and review records. |
| Document processing | PyMuPDF, OCR tools, custom Arabic chunking | Extract, clean, split, and enrich official documents. |
| Local services | Docker Compose | Run supporting services locally during development. |

## 📚 Official Source Metadata | البيانات الوصفية للمصادر

<div dir="rtl" align="right">

لضمان إمكانية تتبع كل معلومة إلى أصلها، يستهدف تصميم قاعدة المعرفة ربط كل مقطع نصي (Chunk) بالحقول الوصفية الثمانية التالية:

</div>

| Field | Purpose |
|---|---|
| `document_title` | Title of the official document or guide. |
| `government_authority` | Government authority that issued the document. |
| `original_url` | Original URL on the official portal. |
| `publication_date` | Official publication date. |
| `last_updated_date` | Date of the latest published update, when available. |
| `service_category` | Service category, such as `civil_status`. |
| `last_verification_date` | Deprecated legacy field; use the recorded human-review action timestamp (`reviewed_at`). |
| `document_version` | Document version used for change tracking. |

<a id="getting-started"></a>
## 🚀 Getting Started | التشغيل المحلي

### Prerequisites | المتطلبات

- Python **3.11 or later**
- Node.js **18 or later** and npm
- Docker Engine / Docker Desktop with Docker Compose
- Git

### 1. Clone the repository

Replace `<YOUR_GITHUB_USERNAME>` with the account or organization that hosts the repository.

```bash
git clone https://github.com/<YOUR_GITHUB_USERNAME>/haqi-civictech-ai.git
cd haqi-civictech-ai
```

### 2. Configure environment variables

If the repository includes `.env.example`, create your local environment file and fill in the required values:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

**Never commit `.env` or real API keys, passwords, database credentials, or tokens.**

### 3. Start Docker infrastructure (PostgreSQL + pgvector & MLflow)

From the repository root (see [`compose.yaml`](compose.yaml)):

```bash
docker compose up -d postgres mlflow
```

### 4. Configure Local LLM (Ollama — `qwen3.5:2b-q4_K_M`)

HAQI's tested local LLM configuration uses Ollama natively on the same machine with **`qwen3.5:2b-q4_K_M`**:

```bash
# Install Ollama from https://ollama.com/download, then pull the tested 2B model:
ollama pull qwen3.5:2b-q4_K_M
ollama list
```

Configure local mode via environment variables (or untracked `.env`, matching [`.env.example`](.env.example)):

```dotenv
LLM_MODE=local
LLM_BASE_URL=http://127.0.0.1:11434/v1
LLM_MODEL=qwen3.5:2b-q4_K_M
LLM_API_KEY=
LLM_TIMEOUT=60
LLM_MAX_TOKENS=512
LLM_CONTEXT_LENGTH=4096
# Optional Hybrid BM25 + E5 retrieval (defaults to bm25):
RETRIEVAL_MODE=hybrid
EMBEDDING_MODEL_ID=intfloat/multilingual-e5-small
```

- **No API key** is required in `LLM_MODE=local` (leave `LLM_API_KEY` empty).
- **No external fallback**: local mode never sends citizen questions or evidence to external APIs; provider failures or rejected citations preserve grounded deterministic fallback or safe abstention.
- `OllamaLocalProvider` uses Ollama's native `/api/chat` with explicit `options.num_ctx` (`4096`) and `think: false` to prevent unbounded context allocation and hidden reasoning sprawl.

### 5. Set up and start the backend

```bash
# Create and activate a Python 3.11+ virtual environment, then install dependencies:
pip install -r backend/requirements.txt

# Apply canonical Alembic migrations (head: 9e2f4a7c8b10):
cd backend
alembic -c alembic.ini upgrade head

# Start FastAPI (set ADMIN_API_KEY in memory to enable /review admin routes):
uvicorn main:app --host 127.0.0.1 --port 8000
```

Verify backend health and readiness:
- Readiness (DB + schema head): `http://127.0.0.1:8000/api/v1/ready`
- Health: `http://127.0.0.1:8000/api/v1/health`
- Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

### 6. Set up and start the frontend

Open a second terminal from the repository root:

```bash
cd frontend
npm install
npm run dev -- --host localhost --port 5173
```

Open the local website at `http://localhost:5173`:
- **Citizen Assistant**: `http://localhost:5173/assistant`
- **Admin Source Review & LLM Monitoring Panel**: `http://localhost:5173/review` (protected by `ADMIN_API_KEY` via `X-Admin-Key`; displays active LLM mode, provider, model, privacy note, and live `POST /api/v1/admin/llm/test-connection` diagnostics without exposing secrets).

### 7. Data Provenance & Source Verification

HAQI enforces verified-only retrieval:
- Authorities and official domains are registered in `government_authorities` (strict HTTPS, DNS public-unicast IP check, label-boundary hostname validation rejecting deceptive domains such as `moss.gov.eg.attacker.example`).
- Ingested documents record immutable snapshots and dual SHA-256 fingerprints (`raw_response_sha256` and normalized `extracted_content_sha256`).
- Only chunks whose latest append-only `source_review_events` record matches the current metadata and extracted-content fingerprints with `verification_status="verified"` are eligible for RAG retrieval.
- **Provisional AI review caveat**: Local MVP acceptance databases use explicitly labeled provisional AI-assisted reviews (`ai-provisional-review-antigravity`) for testing only. Provisional AI approval is **not** final human or institutional verification and must be reviewed and replaced by authorized human reviewers before any production deployment.

### 8. Testing & Verification Commands

```bash
# Backend regression suite (pytest)
pytest backend/tests -q

# Backend lint check (Ruff)
ruff check backend

# Frontend TypeScript + production build
cd frontend && npm run build
```

Measured single-machine Qwen 2B (`qwen3.5:2b-q4_K_M`, Windows 11, RTX 3050 Laptop 4 GB VRAM, 16 GB RAM) runtime profile:
- **GPU fit**: `100% GPU`, `1.6 GB` resident, peak `2,273–2,405 MiB` VRAM at `num_ctx=4096`.
- **Direct Ollama warm throughput**: `61.17 tokens/sec`, `1.283 s` TTFT (`6.528 s` cold load).
- **Backend RAG latency**: `5.05–6.47 s` (BM25) / `2.57–3.60 s` (Hybrid BM25 + `multilingual-e5-small`).
- **Website chat UI latency** (Chrome, Hybrid + Qwen 2B): `3.57–5.65 s` warm (`14.79 s` first cold-load turn), `0.53 s` safe abstention.

### 9. Known Limitations & Remaining Production Blockers

- **Not production-ready**: `ADMIN_API_KEY` is a shared secret with free-text `reviewer_id`; individual authenticated administrator accounts (OIDC/SSO or signed per-admin tokens) are required before production.
- **Human verification pending**: Local acceptance sources carry provisional AI-assisted approval only, not final human or institutional verification.
- **Official source coverage**: **7 of 12** audited official sources are currently recovered and provisionally verified across **4 registered Egyptian government authorities** (`moss.gov.eg`, `moi.gov.eg`, `khadamatmisr.gov.eg`, `nosi.gov.eg`). The remaining 5 audited records are truthfully classified without fabrication (`DUPLICATE_SOURCE`, `LOGIN_REQUIRED` Keycloak wall, directory/empty `CONTENT_EXTRACTION_FAILED`, and server-side TLS `OFFICIAL_SOURCE_BUT_FETCH_FAILED`). Not all Egyptian government services are covered.
- **Official Government Web Search (`OFFICIAL_WEB_SEARCH_ENABLED`)**: Restricted strictly to active registered authorities and approved domains via `OfficialGovernmentSearchService`. Default `sitemap` mode sends zero queries to external search providers; optional `api` mode sends only minimal PII-stripped service terms + `site:<gov.eg>` and remains disabled until valid credentials are configured. Search snippets are never treated as evidence — every candidate URL is fetched through HAQI's SSRF-protected, HTTPS-only fetcher.
- **Strict Evidence-Only & Missing-Fact Behavior**: `EvidenceCoverageAnalyzer` separates requested facts (fees, duration, documents, eligibility, income limit, benefit amount, steps, payment method, locations) into four explicit states (`explicitly_stated`, `explicitly_not_applicable`, `not_mentioned_in_source`, `no_official_evidence`), rejects unsupported "free/zero-fee" claims, and transparently notifies citizens when a requested fee, duration, or income limit is not specified in the reviewed official source.
- **2B small-model citation reliability**: `qwen3.5:2b-q4_K_M` is fast and fits 4 GB VRAM cleanly (`4/5` MOSS, `1/2` MOI Passport, and recovered NOSI direct LLM passes in live testing; rejected generations safely fall back to verified deterministic output rather than hallucinating).

See the complete Arabic-first **[HAQI Team Handbook (`docs/team-handbook/README.md`)](docs/team-handbook/README.md)**, the **[Azure Migration & Cost Assessment (`docs/AZURE_MIGRATION_ASSESSMENT.md`)](docs/AZURE_MIGRATION_ASSESSMENT.md)**, as well as [`docs/setup.md`](docs/setup.md), [`docs/architecture.md`](docs/architecture.md), [`docs/data-contracts.md`](docs/data-contracts.md), and [`docs/DEVICE_B_ACCEPTANCE_REPORT.md`](docs/DEVICE_B_ACCEPTANCE_REPORT.md).

## 📊 Evaluation Methodology | منهجية التقييم

<div dir="rtl" align="right">

يستهدف تقييم النظام مجموعة بيانات عربية مرجعية تتم مراجعتها يدويًا، مع قياس الجودة عبر أربعة محاور:

</div>

| Evaluation area | Metrics |
|---|---|
| Retrieval quality | `Recall@K`, `MRR`, `nDCG` |
| Answer quality and grounding | `Faithfulness`, `Answer Accuracy`, `Citation Precision` |
| Safety and reliability | `Abstention Quality`, `Unsupported Claim Rate` |
| Performance | `Retrieval Time`, `End-to-End Response Latency` |

## 🔐 Data, Documents & Third-Party Content

HAQI is designed to reference official sources, but the right to reuse or redistribute a source document, dataset, image, or other third-party asset depends on that material's own terms. The repository's software license does not automatically relicense external content.

<div dir="rtl" align="right">

يجب التأكد من شروط استخدام وإعادة نشر أي وثائق أو بيانات أو صور أو مواد تابعة لجهات خارجية قبل إضافتها إلى المستودع. وجود رابط لمصدر حكومي لا يعني تلقائيًا أن جميع محتوياته متاحة لإعادة النشر تحت رخصة المشروع.

</div>

## 📄 License | الترخيص

The HAQI source code is licensed under the **MIT License**. See [`LICENSE`](LICENSE) for the full text. Third-party documents, datasets, assets, and trademarks may be subject to separate terms.

---

<div align="center">

**«حقي لا يكتفي بالإجابة؛ بل يوضح للمواطن الطريق، ويُريه الدليل.»**

*HAQI — Clear steps. Traceable evidence.*

</div>
