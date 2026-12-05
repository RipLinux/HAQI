# HAQI — Live Azure Deployment Report

> **Deployment Date:** 2026-12-05 | **Environment:** Controlled Demo/Staging (`rg-haqi-demo-frc`) | **Subscription Type:** Azure for Students (`Enabled`, spending limit preserved, no Pay-As-You-Go upgrade)

---

## 1. Live Application URLs (Verified HTTPS)
- **Frontend (Arabic RTL Web App):** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
- **Backend API (FastAPI):** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
- **Health Endpoint:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1/health
- **Readiness Endpoint:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1/ready

---

## 2. Provisioned Azure Resource Inventory (`rg-haqi-demo-frc`)

| # | Resource Name | Azure Service | Region | SKU / Config | Status |
|---|---|---|---|---|---|
| 1 | `rg-haqi-demo-frc` | Resource Group | `francecentral` | — | **LIVE** |
| 2 | `ca-haqi-frontend-demo` | Azure Container Apps | `francecentral` | Consumption (`0.25 vCPU / 0.5 GiB`, `minReplicas: 0`, Nginx RTL SPA) | **LIVE (`HTTP 200`)** |
| 3 | `ca-haqi-backend-demo` | Azure Container Apps | `francecentral` | Consumption (`1.0 vCPU / 2.0 GiB`, `minReplicas: 0`, FastAPI) | **LIVE (`HTTP 200`)** |
| 4 | `ca-haqi-ollama-demo` | Azure Container Apps (Internal) | `francecentral` | Consumption (`2.0 vCPU / 4.0 GiB`, `minReplicas: 0`, `external: false`) | **Provisioned (ephemeral model pull pending)** |
| 5 | `cae-haqi-demo-frc` | Container Apps Environment | `francecentral` | Consumption | **LIVE** |
| 6 | `pg-haqi-demo-esp-grjjly` | PostgreSQL Flexible Server 16 | `spaincentral` *(policy-allowed EU region; `francecentral` had temporary `B1ms` capacity exhaustion)* | `Standard_B1ms` (`1 vCore / 2 GiB`, `32 GiB`, `pgvector 0.8.7`, `require_secure_transport=ON`) | **LIVE (14 tables, Alembic `9e2f4a7c8b10`)** |
| 7 | `acrhaqidemogrjjly` | Azure Container Registry | `francecentral` | `Basic` (`haqi-backend:2fa1a8f`, `haqi-frontend:2fa1a8f`) | **LIVE** |
| 8 | `kv-haqi-demo-grjjly` | Azure Key Vault | `francecentral` | `Standard` (RBAC enabled, `database-url` backed up) | **LIVE** |
| 9 | `sthaqidemogrjjly` | Azure Blob Storage | `francecentral` | `Standard_LRS` (`official-source-snapshots`, private access) | **LIVE** |
| 10 | `law-haqi-demo-frc` + `appi-haqi-demo-frc` | Log Analytics + App Insights | `francecentral` | `PerGB2018` (30-day retention) | **LIVE** |
| 11 | `id-haqi-runtime-demo` | User-Assigned Managed Identity | `francecentral` | Scoped `AcrPull` + `Key Vault Secrets User` | **LIVE** |

---

## 3. Database, Security, Entra ID & GitHub OIDC Status
- **Database (`pg-haqi-demo-esp-grjjly.postgres.database.azure.com`):**
  - `pgvector 0.8.7` enabled; Alembic upgraded cleanly to head `9e2f4a7c8b10` (**14 canonical tables**).
  - `require_secure_transport=ON` + `sslmode=require`; temporary migration IP firewall rule was immediately deleted after migration (only `AllowAzureServicesOnly` remains).
  - **Source Approval Integrity:** None of the 7 pending official sources in `docs/HUMAN_SOURCE_REVIEW_CHECKLIST.md` were auto-approved in Azure; unapproved sources are strictly blocked by `_is_verified_active_source`.
- **Microsoft Entra ID (`HAQI-Demo-Backend`):**
  - App Registration created with API Audience (`api://2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee`) and App Roles `HAQI.Admin` and `HAQI.Reviewer`.
  - Service Principal granted least-privilege `Contributor` scoped **strictly** to `rg-haqi-demo-frc`.
  - Backend enforces `ADMIN_AUTH_MODE=oidc`; verified live that unauthenticated requests with forged `X-User-Role: admin` return **`HTTP 401` (`Missing Bearer OIDC token`)**.
- **GitHub OIDC Federation:**
  - Federated credential `github-oidc-dev-branch` configured on Entra ID for `repo:RipLinux/HAQI:ref:refs/heads/transfer/device-b-acceptance-2026-12-05` (zero long-lived Azure secrets in GitHub).
- **OWASP Security Headers Verified Live:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Strict-Transport-Security: max-age=31536000; includeSubDomains`.

---

## 4. Cloud LLM Deployment Status (Honest Engineering Assessment)
- **Internal Ollama Container (`ca-haqi-ollama-demo`):** Provisioned in `francecentral` with `external: false` (internal-only) and `minReplicas: 0` (`$0` idle). Because `ca-haqi-ollama-demo` uses ephemeral container storage and `qwen3.5:2b-q4_K_M` (`1.6 GB`) is not baked into the stock `ollama/ollama:latest` image, live cloud LLM generation is **NOT YET ACTIVE** until either:
  1. An Azure Files share is mounted to `/root/.ollama` on `ca-haqi-ollama-demo` (or a custom Ollama image with `qwen3.5:2b-q4_K_M` is pushed to ACR), **OR**
  2. `LLM_MODE=api` is pointed to a Microsoft Foundry Serverless endpoint (`~$0.60–$2.00/mo` for 1,000 queries).
- **Application Resilience Verified:** Because retrieval, evidence validation, and safe abstention are cleanly separated from generation, the live cloud backend operates cleanly without crashing even while no cloud LLM weights are loaded.

---

## 5. Live Azure End-to-End Acceptance Results
- **Frontend HTTPS (`GET /`):** `HTTP 200`, `dir="rtl"`, `has_localhost=False`, `X-Content-Type-Options: nosniff`.
- **Backend `/api/v1/health` & `/api/v1/ready`:** `HTTP 200`, `postgresql_sqlalchemy` healthy.
- **Unauthorized Admin Check (`GET /api/v1/admin/llm/status`):** `HTTP 401` (`Missing Bearer OIDC token`).
- **Live Chat / Routing / Unapproved-Source Exclusion:**
  - `إزاي أطلع شهادة ميلاد لابني؟`: `HTTP 200`, `intent=birth_certificate`, `safe_abstention`, `0` citations (zero NOSI leakage).
  - `NOSI` & `MOJ-NOTARY` (unapproved in cloud DB): `HTTP 200`, `safe_abstention`, `0` citations (unapproved sources strictly excluded).
  - `ما هي شروط تجديد رخصة القيادة؟`: `HTTP 200`, `safe_abstention`, `0` citations.
  - `ح`: `HTTP 200`, `clarification_needed`, `0` citations.

---

## 6. Estimated Monthly Cost & Remaining Credit
- **Estimated Ongoing Demo Cost:** `~$21–$25 / month` (`PostgreSQL B1ms $16.09` + `ACR Basic $5.00` + `Container Apps $0–$3` with `minReplicas=0` + `Blob/KV/Monitor <$1`).
- **Cost-Saving Command Between Demos:** Run `az postgres flexible-server stop -g rg-haqi-demo-frc -n pg-haqi-demo-esp-grjjly` to drop ongoing cost to **`~$9–$10/month`**!
- **Remaining Azure for Students Credit:** Not exposed numerically via `az consumption` CLI on student subscriptions (`pretaxCost: None`); verify exact remaining dollar balance in the **Azure Education Hub** portal.

---

## 7. Remaining Blockers & Exact Actions Requiring User Intervention
1. **Human Source Approval:** Assign yourself `HAQI.Admin` / `HAQI.Reviewer` in Microsoft Entra ID (`Enterprise Applications -> HAQI-Demo-Backend -> Users and groups`) and explicitly approve the 7 official sources in `docs/HUMAN_SOURCE_REVIEW_CHECKLIST.md` before citizens can receive verified answers in the cloud environment.
2. **Activate Cloud LLM Weights:** Choose whether to (a) mount Azure Files / bake `qwen3.5:2b-q4_K_M` into `ca-haqi-ollama-demo`, or (b) configure `LLM_MODE=api` with a Microsoft Foundry Serverless endpoint.
3. **GitHub Repository Variables (for automated manual OIDC deploys):** Add `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_ACR_NAME=acrhaqidemogrjjly`, `AZURE_RESOURCE_GROUP=rg-haqi-demo-frc`, `AZURE_CONTAINER_APP_NAME=ca-haqi-backend-demo`, and `HAQI_BACKEND_API_URL=https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1` in GitHub Repository Settings → Variables.
