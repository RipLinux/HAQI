# HAQI (حقي) — Grounded Egyptian Government-Services AI Assistant

> **Independent Citizen-Assistance Project Notice:** HAQI (حقي) is an independent academic and engineering AI assistant that retrieves and cites official Egyptian `.gov.eg` government portals. It is **not** an official Egyptian government website or affiliated with any ministry. Always confirm final legal requirements, fees, and appointments on the linked official `.gov.eg` authority portal.

**HAQI (حقي)** is a production-deployed, Arabic-first, **Verified-Evidence-Only Retrieval-Augmented Generation (RAG)** assistant for Egyptian public services. It answers citizen questions in clear Arabic (understanding both Egyptian colloquial Arabic and Modern Standard Arabic), grounds every factual claim in verified official `.gov.eg` sources with inline `[E#]` citations, and enforces **Safe Abstention** whenever official verified evidence is missing, incomplete, or out of scope.

---

## Live Production Deployment (Microsoft Azure)

| Service | Live URL | Region | Deployed Code SHA |
| --- | --- | --- | --- |
| **Frontend (React + Vite RTL)** | https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io | `francecentral` | `aaa0cf8` |
| **Backend API (FastAPI)** | https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io | `francecentral` | `aaa0cf8` |
| **API Health / Readiness** | `/api/v1/health` · `/api/v1/ready` | `francecentral` | `aaa0cf8` |
| **Database (PostgreSQL 16 + pgvector 0.8.7)** | Azure Flexible Server (private/TLS) | `spaincentral` | Alembic `9e2f4a7c8b10` |
| **Primary LLM (Azure AI)** | `gpt-4.1-mini` (`2025-04-14`, `LLM_MODE=api`) | `francecentral` | Managed via Key Vault |
| **Standby Fallback LLM** | `qwen3.5:2b-q4_K_M` (`ca-haqi-ollama-demo`, `minReplicas: 0`) | `francecentral` | `$0` idle standby |

---

## Live Application Screenshots

| Citizen Assistant Home (Arabic RTL) | Verified Answer with Inline `[E#]` Citations |
| :---: | :---: |
| ![HAQI Citizen Assistant Home](docs/assets/live_assistant_home.png) | ![HAQI National ID Answer](docs/assets/live_assistant_nid_answer.png) |

| Passport Guidance with Official Sources | Official `.gov.eg` Sources Catalog (`312` Links) |
| :---: | :---: |
| ![HAQI Passport Answer](docs/assets/live_assistant_passport_answer.png) | ![HAQI Official Sources Catalog](docs/assets/live_sources_catalog.png) |

<p align="center">
  <img src="docs/assets/live_assistant_mobile.png" alt="HAQI Mobile RTL Responsive View" width="340" />
</p>

---

## Verified Production Metrics (`aaa0cf8`)

| Dimension | Verified Result | Notes |
| --- | --- | --- |
| **Official Knowledge Base** | **151 unique verified `.gov.eg` documents** (`248` chunks, `234` active 384-dim E5 embeddings) | `156` total cataloged (`5` legacy records resolved `rejected`, `0` pending) across **8 Egyptian authorities** |
| **Head-to-Head Model Upgrade** | `12.15 s` → **`1.64 s`** mean (`9.12 s` → **`1.53 s`** TTFT; `8.5` → **`71.3 tok/s`**) | Direct inference upgrade from CPU `qwen3.5:2b-q4_K_M` to Azure AI `gpt-4.1-mini` |
| **Live Azure E2E Latency (Fresh)** | **`2.23 s`** warm-process mean (`3.17 s` incl. cold ONNX load; `llm_time_ms = 870–1,310 ms`) | Improved from `14.69 s` fresh mean / `21.50 s` P95 on Qwen 2B |
| **Live Azure E2E Latency (Cached)** | **`0.96 s`** mean (`hit = 1.0`) | Bounded in-process `public_answer_cache` & `query_embedding_cache` |
| **Live Concurrency Load Test** | **10/10** concurrent users (`0%` error, `P50 = 2.84 s`, `P95 = 4.70 s`) | 1 user `P95 0.99 s`; 5 users `P95 2.68 s` |
| **Live Browser E2E (Playwright)** | **6/6** suggestions, **12/12** supported (`12/12` direct LLM, `0` fallbacks), **2/2** safe abstentions | Desktop + Mobile `390px` RTL (`overflowX=false`, `0` console errors) |
| **100-Question Evaluation Suite** | **100 / 100** | 50 supported, 15 follow-ups, 10 ambiguous, 15 unrelated, 10 adversarial/new-authority |
| **Automated Quality Gates** | **285 passed, 0 failed** (`pytest`), `ruff` clean, Vite build clean | GitHub Actions CI green |
| **Estimated Monthly Azure Cost** | **~$22–$25 / month** (`Azure for Students` credit) | Down from ~$35–$48/month after scaling Ollama standby to `0` |

---

## Core Capabilities & Safety Architecture

1. **Hybrid Arabic Retrieval (`BM25 + E5 pgvector + RRF`)**: Combines Arabic-normalized lexical BM25 with a baked `118 MB` INT8 ONNX `intfloat/multilingual-e5-small` (`384`-dim) semantic encoder and PostgreSQL `pgvector` cosine search, fused via Reciprocal Rank Fusion (RRF).
2. **Egyptian Dialect & Conversational Continuity**: Understands Egyptian colloquial phrasing (e.g., *بطاقة بدل فاقد*, *تجديد الباسبور*, *تكافل وكرامة*, *شهادة ميلاد كمبيوتر*) and resolves multi-turn follow-up questions against session context.
3. **Strict Authority Routing & Verified-Only Filtering**: Every document must belong to an active official `.gov.eg` authority (`khadamatmisr`, `moss`, `moi`, `nosi`, `cairo`, `mol`, `eta`, `cpa`) and hold `verification_status=approved` + `source_status=verified` before entering retrieval.
4. **Per-Sentence `[E#]` Citation Validation & Safe Abstention**: `EvidenceValidator` verifies that every factual sentence maps to retrieved official evidence. If evidence is absent, ambiguous, or out of scope, HAQI abstains safely rather than hallucinating fees, deadlines, or legal eligibility.
5. **Streaming SSE Responses**: `POST /api/v1/chat/stream` streams real-time tokens and structured citation metadata to the React RTL UI.
6. **Human-in-the-Loop Governance**: Dedicated Source Review workflow (`/api/v1/documents/{doc_code}/review-package` and `/reviews`) with `ADMIN_AUTH_MODE` supporting `api_key` (local dev) and Microsoft Entra ID `oidc` RBAC (`HAQI.Admin`, `HAQI.Reviewer`).

---

## Architecture Overview

```mermaid
flowchart LR
    U["Citizen (Arabic RTL Browser)"] --> FE["React + Vite Frontend\n(Azure Container App)"]
    FE -->|HTTPS / SSE| BE["FastAPI Backend\n(Azure Container App)"]
    BE --> CACHE["Bounded In-Process Cache\n(Embeddings + Public Answers)"]
    BE --> RET["Hybrid Retriever\nBM25 + INT8 ONNX E5 (384-d) + RRF"]
    RET --> DB[("Azure PostgreSQL 16\n+ pgvector 0.8.7")]
    BE --> ROUTER["Authority Router &\nVerified-Only Filter"]
    BE --> LLM["Azure AI gpt-4.1-mini\n(Key Vault Secret)"]
    BE -.-> OLLAMA["Standby Ollama\nqwen3.5:2b-q4_K_M (0 replicas)"]
    LLM --> VAL["EvidenceValidator\nPer-Sentence [E#] + Safe Abstention"]
    VAL --> FE
```

---

## Quick Start (Local Development)

### Prerequisites
- Python 3.11+ (with `.venv` or `uv`)
- Node.js 20+ and `npm`
- PostgreSQL 16 with `pgvector` (or Docker Desktop with `docker compose`)
- Local Ollama (`qwen3.5:2b-q4_K_M`) **or** an OpenAI-compatible API key (`LLM_MODE=api`)

### 1. Clone & Configure Environment
```powershell
git clone https://github.com/RipLinux/HAQI.git
cd HAQI
Copy-Item .env.example .env
# Edit .env with your local PostgreSQL password and LLM settings
```

### 2. Start Backend & Run Migrations
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
.\.venv\Scripts\alembic.exe -c backend\alembic.ini upgrade head
.\.venv\Scripts\uvicorn.exe backend.main:app --reload --port 8000
```

### 3. Start Frontend (RTL React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 4. Run Automated Tests & Checks
```powershell
.\.venv\Scripts\pytest.exe backend/tests -q
.\.venv\Scripts\ruff.exe check backend
cd frontend && npm run build
```

---

## Repository Structure

| Path | Purpose |
| --- | --- |
| `backend/` | FastAPI application (`main.py`), SQLAlchemy models, Alembic migrations, Hybrid RAG pipeline, `EvidenceValidator`, official web search, and `285` automated tests |
| `frontend/` | React + TypeScript + Vite Arabic RTL citizen UI (`/`, `/sources`, `/services`, `/admin/review`) |
| `infra/azure/` | Azure Bicep IaC templates, Container Apps, Key Vault, ACR, and PostgreSQL deployment scripts |
| `docs/` | Complete technical, architectural, AI/RAG, database, API, deployment, privacy, and Arabic user documentation |
| `presentation/` | Complete 40-minute editable Arabic PowerPoint (`HAQI_Final_Presentation.pptx`), PDF export, generator script, speaker notes, 5-minute demo script, 32 defense Q&As, and 1-page summary |
| `scripts/` | Official source ingestion, verification, benchmarking, and live acceptance verification scripts |

---

## Documentation Index

- **Overview & Architecture**: [Project Overview](docs/PROJECT_OVERVIEW.md) · [System Architecture](docs/SYSTEM_ARCHITECTURE.md) · [AI & RAG Documentation](docs/AI_AND_RAG_DOCUMENTATION.md)
- **Data & Interfaces**: [Database Documentation](docs/DATABASE_DOCUMENTATION.md) · [API Documentation](docs/API_DOCUMENTATION.md) · [Source Coverage Matrix](docs/SOURCE_COVERAGE_MATRIX.md)
- **Operations & Security**: [Deployment Guide](docs/DEPLOYMENT_GUIDE.md) · [Deployment Report](docs/DEPLOYMENT_REPORT.md) · [Privacy & Data Handling](docs/PRIVACY_AND_DATA_HANDLING.md) · [Security Policy](SECURITY.md)
- **Evaluation & Quality**: [Performance Report](docs/PERFORMANCE_REPORT.md) · [AI Quality Evaluation](docs/AI_QUALITY_EVALUATION.md) · [Testing & Evaluation](docs/TESTING_AND_EVALUATION.md)
- **Guides & Limitations**: [Arabic User Guide (دليل المستخدم)](docs/USER_GUIDE_AR.md) · [Admin & Reviewer Guide](docs/ADMIN_REVIEWER_GUIDE.md) · [Known Limitations & Future Work](docs/KNOWN_LIMITATIONS_AND_FUTURE_WORK.md)
- **Final Defense & Presentation**: [One-Page Summary (AR)](presentation/HAQI_One_Page_Summary_AR.md) · [Speaker Notes (AR)](presentation/HAQI_Speaker_Notes_AR.md) · [5-Minute Demo Script (AR)](presentation/HAQI_Demo_Script_AR.md) · [Defense Q&A (AR)](presentation/HAQI_Defense_QA_AR.md)

---

## Known Limitations

- **Provisional Acceptance Reviews**: Current `151` verified documents carry an explicit provisional AI-assisted acceptance review marker (`PROVISIONAL AI-ASSISTED APPROVAL FOR HAQI MVP ACCEPTANCE TESTING ONLY`) pending formal domain-expert legal sign-off.
- **No Transactional Government Execution**: HAQI provides verified guidance and official portal links; it cannot submit applications, pay fees, or access personal citizen accounts.
- **Cold-Start Latency**: After idle scale-down, the first request may take ~`3–5 s` while the Container App loads the baked `118 MB` INT8 ONNX E5 model.

See [Known Limitations & Future Work](docs/KNOWN_LIMITATIONS_AND_FUTURE_WORK.md) for the complete list.
