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
