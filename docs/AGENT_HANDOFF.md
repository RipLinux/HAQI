# HAQI — Agent Handoff & Session Continuity Log

> **Last Updated:** 2026-12-06 | **Primary Agent:** Google Antigravity (VS Code)

## 1. Current Repository & Release State
- **Active Branch:** `transfer/device-b-acceptance-2026-12-05` (`main` untouched)
- **Deployed Release SHA:** `fe553e7` (matching `haqi-backend:fe553e7` + `haqi-frontend:fe553e7`, CI run `47588940566` = `success`)
- **Live Azure URLs:**
  - Frontend: https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
  - Backend: https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io

## 2. Final Production State
- **Knowledge Base:** **151 unique verified official `.gov.eg` documents** (`156` total, `5` legacy records auditably resolved, `0` pending), **248 indexed chunks**, **234 `384`-dim E5 embeddings** across **8 Egyptian authorities** (`khadamatmisr`, `moss`, `moi`, `nosi`, `cairo`, `mol`, `eta`, `cpa`).
- **Retrieval & LLM:** `RETRIEVAL_MODE=hybrid` (BM25 + baked `118 MB` ONNX `intfloat/multilingual-e5-small` + `pgvector 0.8.7` + RRF), `qwen3.5:2b-q4_K_M` on `ca-haqi-ollama-demo` (`2.0 vCPU / 4.0 GiB`, `minReplicas: 1`), Arabic PDF RTL reading order fixed in `pdf_extractor.py`, out-of-scope detection & bounded citation repair active.
- **Verification:** `285 passed`, `ruff` clean, `100/100` AI & safety benchmark, live Playwright Desktop + Mobile RTL passed with `CONSOLE_ERRORS=0`.
- **Full Reports:** `docs/DEPLOYMENT_REPORT.md` & `docs/SOURCE_COVERAGE_MATRIX.md`.
