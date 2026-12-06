# HAQI — Agent Handoff & Session Continuity Log

> **Last Updated:** 2026-12-06 | **Primary Agent:** Google Antigravity (VS Code)

## 1. Current Repository & Production Release
- **Branch:** `transfer/device-b-acceptance-2026-12-05` (`main` untouched)
- **Deployed Code Release SHA:** `aaa0cf8` (`haqi-backend:aaa0cf8` + `haqi-frontend:aaa0cf8`, CI run `47591917180` = `success`)
- **Live Azure URLs:**
  - Frontend: https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
  - Backend: https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io

## 2. Final Delivered Architecture
- **Primary LLM:** Azure AI `gpt-4.1-mini` (`2025-04-14`, `ai-haqi-demo-frc`, `francecentral`, `LLM_MODE=api`, key in Key Vault `azure-ai-api-key` + encrypted ACA secret). Standby fallback: `ca-haqi-ollama-demo` (`qwen3.5:2b-q4_K_M`, `minReplicas: 0`).
- **Retrieval & Caching:** `RETRIEVAL_MODE=hybrid` (BM25 + baked `118 MB` ONNX `intfloat/multilingual-e5-small` + `pgvector 0.8.7` + RRF) + bounded query-embedding & public-answer caching (`backend/app/services/cache.py`) + SSE streaming (`/api/v1/chat/stream`).
- **Knowledge Base:** **151 verified official `.gov.eg` documents** (`156` total, `0` pending), **248 indexed chunks**, **234 `384`-dim E5 embeddings** across **8 Egyptian government authorities**.
- **Reports:** `docs/DEPLOYMENT_REPORT.md`, `docs/PERFORMANCE_REPORT.md`, `docs/AI_QUALITY_EVALUATION.md`, `docs/SOURCE_COVERAGE_MATRIX.md`.


## 3. Final Project Freeze, Documentation & 40-Minute Presentation Package
- **Repository Hygiene:** Removed stray root file `ershpHAQI` and empty `HAQI/` directory; updated `README.md` (with 5 live Azure screenshots in `docs/assets/`), `CONTRIBUTING.md`, `SECURITY.md`, and `.env.example` (placeholders only, 0 secrets).
- **Complete Technical Documentation (`docs/`):** Added `PROJECT_OVERVIEW.md`, `SYSTEM_ARCHITECTURE.md` (5 Mermaid diagrams), `AI_AND_RAG_DOCUMENTATION.md`, `DATABASE_DOCUMENTATION.md` (ER diagram + 13 tables), `API_DOCUMENTATION.md` (28 FastAPI routes), `DEPLOYMENT_GUIDE.md`, `USER_GUIDE_AR.md`, `ADMIN_REVIEWER_GUIDE.md`, `TESTING_AND_EVALUATION.md`, `PRIVACY_AND_DATA_HANDLING.md`, and `KNOWN_LIMITATIONS_AND_FUTURE_WORK.md`.
- **40-Minute Arabic Presentation & Defense Package (`presentation/`):**
  - `HAQI_Final_Presentation.pptx` (30 editable Arabic RTL slides, embedded Arabic speaker notes on all 30 slides, live Azure screenshots)
  - `HAQI_Final_Presentation.pdf` (exported directly via Microsoft PowerPoint COM)
  - `HAQI_Presentation_Source/build_presentation.py` (reproducible generator script)
  - `HAQI_Speaker_Notes_AR.md`, `HAQI_Demo_Script_AR.md`, `HAQI_Defense_QA_AR.md` (32 Q&As), `HAQI_One_Page_Summary_AR.md`.
- **Deployment Status:** No runtime code changed in the freeze commit; live Azure containers remain on verified release `aaa0cf8`.


## 4. Final Template Adaptation, Rejected Source Cleanup & Admin Access Release (`3ec68e0`)
- **Live Deployed Runtime Release SHA:** `3ec68e0` (`haqi-backend:3ec68e0` + `haqi-frontend:3ec68e0` in `rg-haqi-demo-frc`, CI run `47658407163` = `success`).
- **Rejected Source Exclusion:** All 5 legacy/rejected records (`CSO-NID-2025-V3`, `CSO-CERT-2025-V2`, `MOSS-PENSION-2025-V2`, `MOL-EMPLOYMENT-CERTIFICATE-2026`, `NOSI-INSURANCE-PERIODS`) are excluded from `/sources`, `GET /api/v1/documents`, `GET /api/v1/services`, `GET /api/v1/health`, and RAG retrieval (**151 verified official sources** live across **8 authorities**, `0` leaked), while audit history is preserved under `GET /api/v1/admin/documents` (`401` unauthenticated).
- **Verified Admin Interface & Auth:** `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review` (`ADMIN_AUTH_MODE=oidc`, Microsoft Entra ID `HAQI-Demo-Backend`, roles `HAQI.Admin` & `HAQI.Reviewer`; no shared admin key in production; runtime secrets in `kv-haqi-demo-grjjly`). Full guide in `docs/ADMIN_ACCESS_AND_SOURCE_MANAGEMENT.md` and `README.md`.
- **Official Adapted Presentation:** `presentation/HAQI_Final_Presentation.pptx` + `presentation/HAQI_Final_Presentation.pdf` (30 editable Arabic RTL slides adapted directly from `presentation/HAQI_Presentation_Source/Original_Supplied_Template.pptx` preserving its exact Navy/Blue/Teal palette, MCIT+DEPI logos, and team roster).
