# HAQI — Final Production Azure Deployment Report

> **Last Verified:** 2026-12-06 | **Release:** `aaa0cf8` (`haqi-backend:aaa0cf8` + `haqi-frontend:aaa0cf8`) | **Subscription:** Azure for Students (`Enabled`, spending limit preserved, no Pay-As-You-Go upgrade)

---

## 1. Live Application URLs (Verified HTTPS)
- **Frontend (Arabic RTL Web App):** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io (`haqi-frontend:aaa0cf8`)
- **Backend API (FastAPI):** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io (`haqi-backend:aaa0cf8`)
- **Health / Readiness:** `/api/v1/health` (`HTTP 200`, `156` docs, `248` chunks, `hybrid_retrieval: active`) & `/api/v1/ready` (`HTTP 200`)
- **SSE Streaming:** `/api/v1/chat/stream` (`HTTP 200`, `text/event-stream`)

---

## 2. Production AI, Hybrid Retrieval & Knowledge Base State
- **Primary LLM:** **Azure AI `gpt-4.1-mini` (`2025-04-14`)** on `ai-haqi-demo-frc` (`francecentral`, `GlobalStandard`, key stored in Key Vault `azure-ai-api-key` + encrypted ACA secret, never exposed to frontend).
- **Standby Fallback LLM:** `ca-haqi-ollama-demo` (`qwen3.5:2b-q4_K_M`, scaled to `minReplicas: 0`, `$0` idle).
- **Hybrid Retrieval (`RETRIEVAL_MODE=hybrid`):** BM25 + baked `118 MB` ONNX INT8 `intfloat/multilingual-e5-small` (`384`-dim) + Azure PostgreSQL 16 `pgvector 0.8.7` + RRF + bounded query-embedding & public-answer caching (`cache.py`).
- **Official Knowledge Base:** **151 unique verified `.gov.eg` documents** (`156` total, `5` legacy records auditably resolved, `0` pending), **248 indexed chunks**, **234 `384`-dim E5 embeddings** across **8 Egyptian government authorities** (`khadamatmisr`, `moss`, `moi`, `nosi`, `cairo`, `mol`, `eta`, `cpa`).

---

## 3. Verification & Cost Summary
- **Backend Pytest:** `285 passed, 0 failed` | **Ruff:** `All checks passed!` | **GitHub Actions CI (`aaa0cf8`):** `47591917180` (`success`)
- **Live Playwright Desktop + Mobile Acceptance (`aaa0cf8`):** `6/6` suggestions, `12/12` supported (**`12/12` direct `gpt-4.1-mini` generation**), `2/2` safe abstentions, Mobile `390px` RTL `overflowX=false`, `CONSOLE_ERRORS=0`, `312` `.gov.eg` links on `/sources`.
- **Performance & Load Test:** Fresh warm mean `2.23 s` (`llm=870–1310 ms`), warm cache `0.96 s`, `10/10` concurrent users `P95=4.70 s` (`0%` error). See `docs/PERFORMANCE_REPORT.md` & `docs/AI_QUALITY_EVALUATION.md`.
- **Estimated Monthly Azure Cost:** **~\$22–\$25 USD/month** (reduced from `~$35–$48/mo` by moving Ollama to `minReplicas: 0` standby).


---

## Administrative Interface & Production Auth Verification
- **Admin / Source Review URL:** `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review`
- **Production Auth:** `ADMIN_AUTH_MODE=oidc` via Microsoft Entra ID (`HAQI-Demo-Backend`, App ID `2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee`, roles `HAQI.Admin` and `HAQI.Reviewer`). No shared administrator key is required in production.
- **Azure Key Vault:** `kv-haqi-demo-grjjly` (`rg-haqi-demo-frc`, `francecentral`) storing runtime secrets (`database-url`, `azure-ai-api-key`).
- **Public Source Exclusion:** Rejected/superseded sources (`5` legacy records) are excluded from `/sources`, `GET /api/v1/documents`, `GET /api/v1/services`, `GET /api/v1/health`, and RAG retrieval, leaving **151 active verified official sources** visible to citizens while preserving audit history under `GET /api/v1/admin/documents`.
