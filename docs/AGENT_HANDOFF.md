# HAQI — Agent Handoff & Session Continuity Log

> **Last Updated:** 2026-12-05 | **Primary Agent:** Google Antigravity (VS Code)

## 1. Current Repository & Git State
- **Workspace:** `D:\my-files\Courses\DEPI,AMIT,Microsoft Machine Learning Course\final-project\HAQI`
- **Remote:** `origin` → `https://github.com/RipLinux/HAQI.git` (Git Credential Manager authenticated)
- **Active Branch:** `transfer/device-b-acceptance-2026-12-05`
- **Last Verified Commit SHA:** `2fa1a8fc2be806aebe38c72839973a9dedcc3391` *(CI run `47569034374` PASSED — updating with Live Azure Deployment commit)*
- **CI Workflows:** `.github/workflows/ci.yml` (push/PR) and `.github/workflows/azure-deploy.yml` (manual `workflow_dispatch` GitHub OIDC deployment template).

## 2. Implemented Functionality & Verified Baseline
- **Local LLM Baseline (Exclusive):** `qwen3.5:2b-q4_K_M` via Ollama (`http://127.0.0.1:11434/v1`, `LLM_CONTEXT_LENGTH=4096`, `think: false`, `100% GPU` / `1.6 GB` VRAM on RTX 3050 Laptop 4GB).
- **Hybrid Retrieval:** BM25 + `intfloat/multilingual-e5-small` via RRF (`RETRIEVAL_MODE=hybrid`, 14 E5 embeddings persisted in `haqi_acceptance_20261205`).
- **Official Government Web Search (`backend/app/modules/search/`):** `OfficialGovernmentSearchService` + `OfficialWebSearchProvider` (`IndexedDocumentsSearchProvider`, `OfficialSitemapSearchProvider`, optional `ExternalSearchApiProvider` disabled by default; PII-stripped queries; SSRF-protected `fetch_official_url`; search snippets never treated as evidence).
- **Strict Authority Routing (`backend/app/services/authority_routing.py`):** Fixed the critical birth-certificate regression (`إزاي أطلع شهادة ميلاد لابني؟` now routes strictly to Civil Status / MOI and safely abstains with ZERO NOSI leakage) and cross-session authority leakage (`UNRELATED_TOPIC_CUES`).
- **Strict Evidence-Only Missing-Fact Detection (`backend/app/modules/rag/evidence_coverage.py`):** Distinguishes `explicitly_stated`, `explicitly_not_applicable`, `not_mentioned_in_source`, and `no_official_evidence`; rejects unsupported "free/zero-fee" claims; surfaces RTL transparency banners in `frontend/src/pages/Assistant.tsx`.
- **Phase 2 RAG Fixes:** Fixed `NOSI-INSURANCE-NUMBER-REGISTRATION` (aligned-authority validation in `evidence_validator.py` without weakening thresholds) and `MOJ-NOTARY-2025-V1` (Drupal `.node__content` extraction skipping footer chrome, `ar_chars` increased `264 → 712`), plus Egyptian Arabic dialect normalization (`باسبور`, `توكيل`, `رقم تاميني`).
- **Phase 3 Production Readiness:** Implemented server-side Microsoft Entra ID OIDC JWT + RBAC (`backend/app/security/auth.py` separating `admin`, `reviewer`, `citizen`), OWASP security headers, sliding-window rate limiting, tightened CORS, and log secret/National-ID redaction (`backend/app/security/middleware.py`), plus `docs/HUMAN_SOURCE_REVIEW_CHECKLIST.md`.
- **Phase 4 Azure Readiness (NO DEPLOYMENT):** Hardened `infra/azure/main.bicep` (validated cleanly with `az bicep build` + `az bicep lint`, `rc=0`: liveness/readiness probes, Managed Identity RBAC for ACR/KeyVault/Blob, Key Vault `database-url` secret with `sslmode=require`, PostgreSQL `require_secure_transport=ON`, Azure-services-only firewall), hardened `.github/workflows/azure-deploy.yml` (concurrency lock, rollback revision capture, explicit `run_migrations` opt-in), and recalculated fixed vs consumption-based costs in `docs/AZURE_DEPLOYMENT_PLAN.md` (`~$22–$28/mo` Demo, `~$10–$14/mo` with stopped PostgreSQL between demos). Zero Azure resources created.
- **LLM Architecture:** Kept `qwen3.5:2b-q4_K_M` as local default; enhanced `backend/app/modules/rag/llm/openai_compatible.py` with bounded transient retries (`503`/`429`/timeout, never retrying `401`/`403`) and `last_token_usage` / `cumulative_token_usage` tracking.
  - **7 Provisionally Verified (4 Authorities):** `PILOT-MOSS-1` (`moss.gov.eg`), `MOI-PASSPORT-2025-V2` (`moi.gov.eg`), `MOJ-NOTARY-2025-V1` (`khadamatmisr.gov.eg`), and 4 `NOSI` sources (`nosi.gov.eg`, including `NOSI-INSURANCE-NUMBER-REGISTRATION` recovered via Arabic URL percent-encoding). All retain the explicit provisional AI-assisted review disclaimer.
  - **5 Not Auto-Approved (Truthfully Classified):** `MOSS-PENSION-2025-V2` (`DUPLICATE_SOURCE`), `CSO-NID-2025-V3` (`LOGIN_REQUIRED`), `CSO-CERT-2025-V2` (`CONTENT_EXTRACTION_FAILED`), `NOSI-INSURANCE-PERIODS` (`LOGIN_REQUIRED`), `MOL-EMPLOYMENT-CERTIFICATE-2026` (`OFFICIAL_SOURCE_BUT_FETCH_FAILED`, with live `https://www.labour.gov.eg/` noted for future human review).

## 3. Last Verified Test Outcomes
- **Backend Pytest:** `274 passed, 0 failed` (`.venv\Scripts\pytest.exe backend/tests -q`)
- **Backend Lint:** `All checks passed!` (`.venv\Scripts\ruff.exe check backend`)
- **Frontend Production Build:** `PASS` (`tsc -b && vite build` in `227 ms`)
- **Live Website UI Acceptance (Playwright Chromium on `http://localhost:5173/assistant`, Qwen 2B):** 9/9 scenarios verified with `dir="rtl"`, `CONSOLE_ERRORS=0`, zero cross-authority leakage, and zero invented fees/durations/income limits.

## 4. Database & Active Local Services State
- **Protected Local Databases (Never Drop/Overwrite):** `haqi` (PG 5432), `haqi_acceptance_20261205` (PG 5432, Alembic head `9e2f4a7c8b10`, 7 verified sources, 14 E5 embeddings), `haqi_dev` (PG 5433), `backend/haqi_local.db` (SQLite). Backups stored outside repo at `C:\HAQI-backups\2026-12-05_1835\`.
- **Local Dev Daemons:** Stopped during server restart; restart on demand via `start_backend_acceptance.py` (`8000`) and `cd frontend && npm run dev` (`5173`). Docker PostgreSQL (`5432`/`5433`) and Ollama (`11434`) remain installed locally.

## 5. Live Azure Deployment State (2026-12-05 — DEPLOYED & VERIFIED)
- **Resource Group:** `rg-haqi-demo-frc` (`francecentral`, `Azure for Students`, spending limit preserved).
- **Live Frontend HTTPS:** `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io` (`HTTP 200`, `dir="rtl"`, `CONSOLE_ERRORS=0` in Playwright Chromium).
- **Live Backend HTTPS:** `https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io` (`HTTP 200` on `/api/v1/health` & `/api/v1/ready`, OWASP headers + Entra ID `ADMIN_AUTH_MODE=oidc` returning `401` on unauthorized admin access).
- **Live Database:** `pg-haqi-demo-esp-grjjly.postgres.database.azure.com` (`spaincentral`, `Standard_B1ms`, PG 16 + `pgvector 0.8.7`, Alembic head `9e2f4a7c8b10`, 14 tables, `require_secure_transport=ON`, Azure-services-only firewall).
- **Full Deployment Report:** See `docs/DEPLOYMENT_REPORT.md`.

## 6. Remaining Tasks & Recommended Next Task
1. **Immediate Next Task:** Present the Azure for Students deployment approval package (exact resource names in `francecentral`, SKUs, student-credit estimate, provider registrations for `Microsoft.App` / `Microsoft.Web` / `Microsoft.DBforPostgreSQL`, and GitHub OIDC setup) and wait for explicit user approval before provisioning any cloud resources.
2. **Application Quality Improvements:** Investigate why `NOSI-INSURANCE-NUMBER-REGISTRATION` and `MOJ-NOTARY-2025-V1` still trigger `safe_abstention` in live UI retrieval despite passing authority routing (source identity / URL encoding check in `evidence_validator`), and improve Qwen 2B direct-generation pass rate without weakening `EvidenceValidator`.
3. **Production Blockers:** Individual reviewer auth (Entra ID / OIDC replacing shared `X-Admin-Key`), final human source verification, and onboarding open official documents for the 5 blocked/login-gated services.
