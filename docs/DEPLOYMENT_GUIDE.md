# HAQI (حقي) — Deployment Guide

This guide covers both **local development** and **Microsoft Azure production deployment** using Container Apps, PostgreSQL Flexible Server (`pgvector`), Azure Container Registry (ACR), Azure Key Vault, and Azure AI Services.

---

## 1. Local Development Deployment

### Option A: Native Python + Vite
```powershell
# 1. Configure environment
Copy-Item .env.example .env

# 2. Backend setup & database migrations
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
.\.venv\Scripts\alembic.exe -c backend\alembic.ini upgrade head
.\.venv\Scripts\uvicorn.exe backend.main:app --reload --port 8000

# 3. Frontend setup (separate terminal)
cd frontend
npm install
npm run dev
```

### Option B: Docker Compose
```powershell
docker compose up --build
```
Compose starts PostgreSQL 16 (`pgvector`), the FastAPI backend on port `8000`, and the React/Nginx frontend proxy on port `5173`.

---

## 2. Microsoft Azure Production Architecture

HAQI is deployed under an **Azure for Students** subscription using Infrastructure-as-Code (`infra/azure/`):

| Azure Resource | Name / Configuration | Region | Purpose |
| --- | --- | --- | --- |
| **Container Apps Environment** | `cae-haqi-demo` | `francecentral` | Managed serverless Kubernetes ingress & TLS |
| **Frontend Container App** | `ca-haqi-frontend-demo` (`:aaa0cf8`) | `francecentral` | React RTL SPA + Nginx reverse proxy for `/api/v1` |
| **Backend Container App** | `ca-haqi-backend-demo` (`:aaa0cf8`) | `francecentral` | FastAPI + baked `118 MB` INT8 ONNX E5 (`1 vCPU`, `2 GiB`) |
| **Standby Ollama App** | `ca-haqi-ollama-demo` (`minReplicas: 0`) | `francecentral` | `$0`-idle standby fallback (`qwen3.5:2b-q4_K_M`) |
| **Azure AI Services** | `ai-haqi-demo-frc` (`gpt-4.1-mini`, `2025-04-14`) | `francecentral` | Primary low-latency Arabic LLM (`LLM_MODE=api`) |
| **PostgreSQL 16 + pgvector** | `pg-haqi-demo-esp-grjjly` (`pgvector 0.8.7`) | `spaincentral` | Verified knowledge base, embeddings, and chat sessions |
| **Azure Key Vault** | `kv-haqi-demo-*` | `francecentral` | Stores `DATABASE_URL`, `azure-ai-api-key`, `ADMIN_API_KEY` |
| **Container Registry** | `acrhaqidemogrjjly.azurecr.io` | `francecentral` | Immutable tagged images (`haqi-backend:aaa0cf8`, `haqi-frontend:aaa0cf8`) |

---

## 3. Build, Push & Deploy Workflow

```powershell
# 1. Authenticate with Azure & ACR
az login
az acr login --name acrhaqidemogrjjly

# 2. Build & push immutable SHA-tagged images
$SHA = git rev-parse --short HEAD
docker build -t "acrhaqidemogrjjly.azurecr.io/haqi-backend:$SHA" -f backend/Dockerfile .
docker build -t "acrhaqidemogrjjly.azurecr.io/haqi-frontend:$SHA" -f frontend/Dockerfile frontend
docker push "acrhaqidemogrjjly.azurecr.io/haqi-backend:$SHA"
docker push "acrhaqidemogrjjly.azurecr.io/haqi-frontend:$SHA"

# 3. Update Container Apps revisions
az containerapp update --name ca-haqi-backend-demo --resource-group rg-haqi-demo --image "acrhaqidemogrjjly.azurecr.io/haqi-backend:$SHA"
az containerapp update --name ca-haqi-frontend-demo --resource-group rg-haqi-demo --image "acrhaqidemogrjjly.azurecr.io/haqi-frontend:$SHA"
```

---

## 4. Required Production Environment Variables

| Variable | Production Value / Source |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `DATABASE_URL` | Key Vault secret (`sslmode=require`) |
| `RETRIEVAL_MODE` | `hybrid` |
| `EMBEDDING_MODEL_ID` | `intfloat/multilingual-e5-small` |
| `LLM_MODE` | `api` |
| `LLM_BASE_URL` | `https://ai-haqi-demo-frc.services.ai.azure.com/openai/v1` |
| `LLM_MODEL` | `gpt-4.1-mini` |
| `LLM_API_KEY` | Key Vault secret (`azure-ai-api-key`) |
| `ANONYMOUS_COOKIE_SECURE` | `true` |
| `RATE_LIMIT_ENABLED` | `true` |
| `ADMIN_AUTH_MODE` | `oidc` (production Entra ID) or `api_key` (controlled staging) |

---

## 5. Post-Deployment Verification Checklist

1. `GET /api/v1/health` returns HTTP `200` with `retrieval_mode: hybrid` and `llm_mode: api`.
2. `GET /api/v1/ready` returns HTTP `200` confirming PostgreSQL + `pgvector` readiness.
3. `POST /api/v1/chat` and `POST /api/v1/chat/stream` return grounded Arabic answers with `[E#]` citations.
4. Frontend loads cleanly on desktop and mobile (`390px` RTL) with zero console errors and clickable `.gov.eg` links on `/sources`.
5. Monthly estimated cost remains within **~$22–$25/month** on Azure for Students (with `ca-haqi-ollama-demo` at `minReplicas: 0`).
