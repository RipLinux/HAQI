# HAQI — Agent Handoff & Session Continuity Log

> **Last Updated:** 2026-12-06 | **Primary Agent:** Google Antigravity (VS Code)

## 1. Current Repository & Release State
- **Workspace:** `D:\my-files\Courses\DEPI,AMIT,Microsoft Machine Learning Course\final-project\HAQI`
- **Active Branch:** `transfer/device-b-acceptance-2026-12-05` (`main` untouched)
- **Production Azure URLs:**
  - Frontend: https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
  - Backend: https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io

## 2. Final Delivered Architecture (Live on Azure)
- **Hybrid Retrieval (`RETRIEVAL_MODE=hybrid`):** BM25 + ONNX Runtime `intfloat/multilingual-e5-small` (`118 MB` INT8 ONNX baked into `backend/Dockerfile`, `384`-dim) over Azure PostgreSQL 16 + `pgvector 0.8.7` with Reciprocal Rank Fusion and strict authority routing.
- **Verified Official Government Knowledge Base:** **42 verified official `.gov.eg` documents** (**101 verified chunks**, **101 E5 embeddings**) across **6 Egyptian authorities** (`khadamatmisr.gov.eg`, `cairo.gov.eg`, `labour.gov.eg`, `moss.gov.eg`, `moi.gov.eg`, `nosi.gov.eg`) under `owner_authorized_automated_verification`.
- **Cloud LLM:** `qwen3.5:2b-q4_K_M` on `ca-haqi-ollama-demo` (`2.0 vCPU / 4.0 GiB`, `minReplicas: 1`).
- **Frontend Alignment:** `frontend/src/data/services.ts` `sampleQuestions` aligned with verified services and built with `VITE_API_URL` pointing to `ca-haqi-backend-demo`.

## 3. Verified Acceptance Outcomes
- **Backend Pytest:** `285 passed, 0 failed` | **Ruff:** `All checks passed!` | **Frontend Build:** `PASS`
- **Live Playwright Chromium Acceptance on Azure Frontend:** **6/6 displayed suggestions PASSED (100%)**, **10/10 Egyptian government services PASSED (100%)**, `CONSOLE_ERRORS=0`, `PAGE_ERRORS=0`, `89` official `.gov.eg` links on `/sources`.
- **Full Report:** See `docs/DEPLOYMENT_REPORT.md`.
