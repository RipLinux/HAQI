# HAQI — Agent Handoff & Session Continuity Log

> **Last Updated:** 2026-12-05 | **Primary Agent:** Google Antigravity (VS Code)

## 1. Current Repository & Git State
- **Workspace:** `D:\my-files\Courses\DEPI,AMIT,Microsoft Machine Learning Course\final-project\HAQI`
- **Remote:** `origin` → `https://github.com/RipLinux/HAQI.git` (Git Credential Manager authenticated)
- **Active Branch:** `transfer/device-b-acceptance-2026-12-05`
- **CI Workflows:** `.github/workflows/ci.yml` (push/PR) and `.github/workflows/azure-deploy.yml` (manual `workflow_dispatch` GitHub OIDC deployment).

## 2. Live Azure Production/Demo State (FULLY OPERATIONAL — 2026-12-05)
- **Resource Group:** `rg-haqi-demo-frc` (`francecentral`, `Azure for Students`, spending limit preserved, no Pay-As-You-Go upgrade).
- **Live Frontend HTTPS:** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io (`HTTP 200`, `dir="rtl"`, `CONSOLE_ERRORS=0`, `PAGE_ERRORS=0` in Playwright Chromium).
- **Live Backend HTTPS:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io (`HTTP 200` on `/api/v1/health` & `/api/v1/ready`, image `haqi-backend:livefix-1`, OWASP headers + Entra ID `ADMIN_AUTH_MODE=oidc` returning `HTTP 401` on unauthorized admin access).
- **Live Cloud LLM (`ca-haqi-ollama-demo`):** `qwen3.5:2b-q4_K_M` (`1.95 GB`, `2.0 vCPU / 4.0 GiB`, `minReplicas: 1`, `maxReplicas: 1`, `LLM_CONTEXT_LENGTH=4096`, `think: false`, `LLM_TIMEOUT=120`) — actively generating grounded Arabic answers with zero `provider_error`s.
- **Live Azure PostgreSQL 16 + pgvector:** `pg-haqi-demo-esp-grjjly.postgres.database.azure.com` (`spaincentral`, `Standard_B1ms`, `pgvector 0.8.7`, Alembic head `9e2f4a7c8b10`, 14 tables, `require_secure_transport=ON`, `AllowAzureServicesOnly`).
  - **7 Official `.gov.eg` Sources Approved (`owner_authorized_automated_verification`):** `PILOT-MOSS-1` (`moss.gov.eg`), `MOI-PASSPORT-2025-V2` (`moi.gov.eg`), `MOJ-NOTARY-2025-V1` (`khadamatmisr.gov.eg`), `NOSI-INSURANCE-NUMBER-LOOKUP`, `NOSI-INSURANCE-NUMBER-REGISTRATION`, `NOSI-PENSION-PAYMENT-CHANNEL`, `NOSI-PENSION-PAYMENT-LOOKUP` (`nosi.gov.eg`) — **15 chunks, 15 E5 embeddings, 8,765 Arabic chars**.
  - **5 Restricted Sources Kept Unapproved (Safe Abstention):** `CSO-NID-2025-V3`, `CSO-CERT-2025-V2`, `NOSI-INSURANCE-PERIODS`, `MOL-EMPLOYMENT-CERTIFICATE-2026`, `MOSS-PENSION-2025-V2`.
- **Full Deployment Report:** `docs/DEPLOYMENT_REPORT.md`.

## 3. Latest Engineering Fixes (2026-12-05)
1. **Context Window Budget (`backend/app/modules/rag/context_builder.py` & `rag_service.py`):** Bounded LLM prompt context to `max_chunks=4, max_context_chars=2400` and shortened long percent-encoded URLs inside the prompt JSON (while preserving full official URLs for UI citations), eliminating Ollama HTTP 400 context-overflow errors on multi-chunk MOSS documents.
2. **Title-First Intent Inference & Cross-Authority Tag Healing (`backend/app/database.py`):** Prioritized document title over body text in `_infer_document_intent` and normalized Arabic patterns (`تأميني`/`تامينى`), fixing NOSI insurance-number registration pages that mentioned `"شهادة الميلاد"` in body text from being mis-tagged as `birth_certificate`.
3. **Passport Spelling-Variant Clarification Suppression (`backend/app/services/nlp_integration.py`):** Added `"بسبور"` and prevented dialect/typo-resolved single intents (`عاوز اطلع جواز سافر جديد`) from inheriting `needs_clarification=True`.

## 4. Last Verified Test Outcomes
- **Backend Pytest:** `285 passed, 0 failed` (`.venv\Scripts\pytest.exe backend/tests -q`)
- **Backend Lint:** `All checks passed!` (`.venv\Scripts\ruff.exe check backend`)
- **Frontend Production Build:** `PASS` (`cd frontend && npm run build`)
- **20-Question Live Azure Acceptance Suite:** **`19/20 PASSED (95.0%)`**, **`14` direct live cloud Qwen 2B generations**, **`0` `provider_error`s**, **`4/4` safety abstention/clarification passes**.
- **Live Azure Playwright Chromium UI Acceptance:** `dir="rtl"`, `hasLocalhost=false`, `CONSOLE_ERRORS=0`, `PAGE_ERRORS=0`, live MOSS (`80%` + `moss.gov.eg`), live MOI Passport (`705` + `moi.gov.eg`), live Birth Certificate (`امتناع آمن`), `/sources` (`19` `.gov.eg` links), `/review` loaded cleanly.

## 5. Protected Local Databases
- Never drop or overwrite: `haqi`, `haqi_acceptance_20261205`, `haqi_dev`, `backend/haqi_local.db`. Backups remain outside repo at `C:\HAQI-backups\2026-12-05_1835\`.

## 6. Recommended Next Improvements
1. Bake `qwen3.5:2b-q4_K_M` into a custom ACR Ollama image (or switch to Microsoft Foundry Serverless) so `ca-haqi-ollama-demo` can scale to `minReplicas=0` without losing weights on restart.
2. Add official open-access documents for Civil Status (National ID, Birth Certificate) and Ministry of Labour (`labour.gov.eg`) once accessible without citizen login walls.
3. Optionally enable `RETRIEVAL_MODE=hybrid` in Azure using a lightweight remote/API embedding call against the `15` E5 vectors already persisted in Azure `pgvector`.
