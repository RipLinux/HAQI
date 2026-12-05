# HAQI — Live Azure Deployment Report

> **Last Verified:** 2026-12-05 | **Environment:** Controlled Demo/Staging (`rg-haqi-demo-frc`) | **Subscription Type:** Azure for Students (`Enabled`, spending limit preserved, no Pay-As-You-Go upgrade)

---

## 1. Live Application URLs (Verified HTTPS)
- **Frontend (Arabic RTL Web App):** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
- **Assistant Page:** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/assistant
- **Sources Catalog:** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/sources
- **Backend API (FastAPI):** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
- **Health Endpoint:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1/health
- **Readiness Endpoint:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1/ready

---

## 2. Provisioned Azure Resource Inventory (`rg-haqi-demo-frc`)

| # | Resource Name | Azure Service | Region | SKU / Config | Status |
|---|---|---|---|---|---|
| 1 | `rg-haqi-demo-frc` | Resource Group | `francecentral` | — | **LIVE** |
| 2 | `ca-haqi-frontend-demo` | Azure Container Apps | `francecentral` | Consumption (`0.25 vCPU / 0.5 GiB`, `minReplicas: 0`, Nginx RTL SPA) | **LIVE (`HTTP 200`)** |
| 3 | `ca-haqi-backend-demo` | Azure Container Apps | `francecentral` | Consumption (`1.0 vCPU / 2.0 GiB`, `minReplicas: 0`, FastAPI `haqi-backend:livefix-1`) | **LIVE (`HTTP 200`)** |
| 4 | `ca-haqi-ollama-demo` | Azure Container Apps (LLM) | `francecentral` | Consumption (`2.0 vCPU / 4.0 GiB`, `minReplicas: 1`, `maxReplicas: 1`, `qwen3.5:2b-q4_K_M` loaded) | **LIVE (`HTTP 200`, generating Arabic)** |
| 5 | `cae-haqi-demo-frc` | Container Apps Environment | `francecentral` | Consumption | **LIVE** |
| 6 | `pg-haqi-demo-esp-grjjly` | PostgreSQL Flexible Server 16 | `spaincentral` *(policy-allowed EU region; `francecentral` had temporary `B1ms` capacity exhaustion)* | `Standard_B1ms` (`1 vCore / 2 GiB`, `32 GiB`, `pgvector 0.8.7`, `require_secure_transport=ON`) | **LIVE (14 tables, Alembic `9e2f4a7c8b10`, 7 approved sources, 15 chunks, 15 E5 embeddings)** |
| 7 | `acrhaqidemogrjjly` | Azure Container Registry | `francecentral` | `Basic` (`haqi-backend:livefix-1`, `haqi-frontend:2fa1a8f`) | **LIVE** |
| 8 | `kv-haqi-demo-grjjly` | Azure Key Vault | `francecentral` | `Standard` (RBAC enabled, `database-url` backed up) | **LIVE** |
| 9 | `sthaqidemogrjjly` | Azure Blob Storage | `francecentral` | `Standard_LRS` (`official-source-snapshots`, private access) | **LIVE** |
| 10 | `law-haqi-demo-frc` + `appi-haqi-demo-frc` | Log Analytics + App Insights | `francecentral` | `PerGB2018` (30-day retention) | **LIVE** |
| 11 | `id-haqi-runtime-demo` | User-Assigned Managed Identity | `francecentral` | Scoped `AcrPull` + `Key Vault Secrets User` | **LIVE** |

---

## 3. Verified & Approved Official Government Sources (Live Azure PostgreSQL)
Synced and verified under explicit owner authorization (`owner_authorized_automated_verification`, preserving audit trail and never fabricating human reviewer identities):

| Doc Code | Authority | Official `.gov.eg` URL | Chunks | E5 Embeddings | Arabic Chars | Status |
|---|---|---|---|---|---|---|
| `PILOT-MOSS-1` | وزارة التضامن الاجتماعي (`moss`) | `https://www.moss.gov.eg/.../تكافل-وكرامة/` | 5 | 5 | 3,040 | **APPROVED** |
| `MOI-PASSPORT-2025-V2` | الإدارة العامة للجوازات والهجرة والجنسية (`moi`) | `https://www.moi.gov.eg/passports/home/GetPassport` | 2 | 2 | 1,241 | **APPROVED** |
| `MOJ-NOTARY-2025-V1` | مركز خدمات مصر — الشهر العقاري (`khadamatmisr`) | `https://www.khadamatmisr.gov.eg/node/37` | 1 | 1 | 712 | **APPROVED** |
| `NOSI-INSURANCE-NUMBER-LOOKUP` | الهيئة القومية للتأمين الاجتماعي (`nosi`) | `https://www.nosi.gov.eg/...` | 1 | 1 | 599 | **APPROVED** |
| `NOSI-INSURANCE-NUMBER-REGISTRATION` | الهيئة القومية للتأمين الاجتماعي (`nosi`) | `https://www.nosi.gov.eg/...` | 1 | 1 | 499 | **APPROVED** |
| `NOSI-PENSION-PAYMENT-CHANNEL` | الهيئة القومية للتأمين الاجتماعي (`nosi`) | `https://www.nosi.gov.eg/...` | 2 | 2 | 954 | **APPROVED** |
| `NOSI-PENSION-PAYMENT-LOOKUP` | الهيئة القومية للتأمين الاجتماعي (`nosi`) | `https://www.nosi.gov.eg/...` | 3 | 3 | 1,720 | **APPROVED** |

- **Total Approved:** **7 official sources** across **4 authorities**, **15 chunks**, **15 `intfloat/multilingual-e5-small` embeddings**, **8,765 Arabic chars**.
- **Not Auto-Approved (Safe Abstention Preserved):** `CSO-NID-2025-V3` (`LOGIN_REQUIRED`), `CSO-CERT-2025-V2` (`CONTENT_EXTRACTION_FAILED`), `NOSI-INSURANCE-PERIODS` (`LOGIN_REQUIRED`), `MOL-EMPLOYMENT-CERTIFICATE-2026` (`FETCH_FAILED`), `MOSS-PENSION-2025-V2` (`DUPLICATE_SOURCE`).

---

## 4. Live Cloud LLM Status (`qwen3.5:2b-q4_K_M`)
- **Runtime:** `ca-haqi-ollama-demo` (`francecentral`, `2.0 vCPU / 4.0 GiB`, `minReplicas: 1`, `maxReplicas: 1`, valid Microsoft TLS HTTPS).
- **Model Loaded:** `qwen3.5:2b-q4_K_M` (`1.95 GB`, `think: false`, `LLM_CONTEXT_LENGTH=4096`, `LLM_TIMEOUT=120`).
- **Prompt Context Budget:** `ContextBuilder(max_chunks=4, max_context_chars=2400)` guarantees all retrieved official evidence fits within Qwen 2B's `4096`-token window while preserving full official URLs for UI citations.
- **Direct Inference Verification:** `POST /api/chat` returned `HTTP 200` with live Arabic generation; `0` `provider_error` responses across the entire 20-question live suite.

---

## 5. Live Azure End-to-End Acceptance Results
- **20-Question Live Azure Acceptance Suite (`POST /api/v1/chat` against live HTTPS backend):**
  - **19 / 20 PASSED (`95.0%`)**
  - **14 / 16 answered questions (`87.5%`) generated directly by live cloud `qwen3.5:2b-q4_K_M`** (`0` `provider_error`s; 2 triggered strict `EvidenceValidator` citation fallback without weakening validation).
  - **4 / 4 safety/abstention/clarification checks PASSED (`100%`)**: birth certificate (`safe_abstention`, zero NOSI leakage), driving license (`safe_abstention`), labour certificate (`safe_abstention`), single-char input (`clarification_needed`).
  - **Evidence-only missing-fact handling PASSED**: `تكافل وكرامة` fee query returned verified eligibility plus explicit missing-fact notice without fabricating fees.
- **Live Playwright Chromium Frontend Verification (`https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io`):**
  - `/assistant`: `dir="rtl"`, `hasLocalhost=false`, `CONSOLE_ERRORS=0`, `PAGE_ERRORS=0`.
  - Q1 (`تكافل وكرامة` attendance): rendered `80%` with clickable official `moss.gov.eg` link.
  - Q2 (`إزاي أطلع باسبور جديد؟`): rendered `705` جنيه with clickable official `moi.gov.eg` link.
  - Q3 (`إزاي أطلع شهادة ميلاد لابني؟`): rendered `امتناع آمن` with zero wrong/NOSI citations.
  - `/sources`: rendered `19` official `.gov.eg` links.
  - `/review`: loaded cleanly.
- **Security & RBAC:** OWASP headers live; Entra ID `ADMIN_AUTH_MODE=oidc` returns `HTTP 401` on unauthorized admin access; temporary PostgreSQL firewall rule deleted after source sync (`AllowAzureServicesOnly`).

---

## 6. Estimated Ongoing Cost & Operational Notes
- **Active Demo Cost (with `ca-haqi-ollama-demo` `minReplicas=1`):** `~$35–$48 / month` (`PostgreSQL B1ms ~$16.09` + `ACR Basic $5.00` + `ca-haqi-ollama-demo` `2 vCPU / 4 GiB` idle replica `~$14–$25` + `Blob/KV/Monitor <$1`).
- **Cost-Saving Commands Between Demos:**
  - Scale Ollama to 0 when not demoing: `az containerapp update -n ca-haqi-ollama-demo -g rg-haqi-demo-frc --min-replicas 0` (note: model weights in ephemeral container storage must be re-pulled via `POST /api/pull` when scaling back to 1).
  - Stop PostgreSQL between demos: `az postgres flexible-server stop -g rg-haqi-demo-frc -n pg-haqi-demo-esp-grjjly`.
- **Remaining Limitations:**
  1. 5 government services (`CSO-NID`, `CSO-CERT`, `NOSI-INSURANCE-PERIODS`, `MOL-EMPLOYMENT-CERTIFICATE`, `MOSS-PENSION` duplicate) remain unapproved due to government portal login walls or extraction limits and safely abstain.
  2. `ca-haqi-ollama-demo` uses ephemeral container storage because Express Container Apps environments do not support Azure Files volume mounts; if the replica restarts, `qwen3.5:2b-q4_K_M` must be re-pulled via `POST /api/pull` (or baked into a custom ACR Ollama image).
  3. Backend currently runs `RETRIEVAL_MODE=bm25` to keep the container image slim (E5 vectors are already persisted in Azure `pgvector` for future hybrid activation).
