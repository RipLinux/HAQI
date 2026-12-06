# HAQI — Final Production Azure Deployment & Benchmark Report

> **Last Verified:** 2026-12-06 | **Environment:** Azure Container Apps (`rg-haqi-demo-frc`) | **Subscription:** Azure for Students (`Enabled`, spending limit preserved, no Pay-As-You-Go upgrade)

---

## 1. Live Application URLs (Verified HTTPS)
- **Frontend (Arabic RTL Web App):** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io (`haqi-frontend:fe553e7`)
- **Backend API (FastAPI):** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io (`haqi-backend:fe553e7`)
- **Health Endpoint:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1/health (`HTTP 200`, `156` docs, `248` chunks, `hybrid_retrieval: active`)
- **Readiness Endpoint:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1/ready (`HTTP 200`)

---

## 2. Final Expanded Official Government Knowledge Base (Live Azure PostgreSQL)
- **Previous Baseline:** 42 verified official documents, 6 authorities, 101 embeddings
- **Final Delivered State:**
  - **151 unique verified official `.gov.eg` documents** (`+109` newly ingested, `0` failures, `owner_authorized_automated_verification`)
  - **156 total cataloged documents** (`151` verified + `5` legacy records auditably resolved as `rejected`, `0` lingering `pending_review`)
  - **248 indexed chunks** & **234 persisted `384`-dim `intfloat/multilingual-e5-small` embeddings** in Azure PostgreSQL 16 (`pgvector 0.8.7`, Alembic head `9e2f4a7c8b10`, `41` indexes)
  - **8 Registered Official Egyptian Authorities:**
    1. `khadamatmisr` (`khadamatmisr.gov.eg`) — Civil Status (National ID, Birth/Death/Marriage/Family certificates), Passports, Forensics, Traffic, Health Insurance, Social Insurance, Notary & Contracts
    2. `moss` (`moss.gov.eg`) — Takaful & Karama, Complaints, Foster Families, Disability Services, Social Protection
    3. `moi` (`moi.gov.eg`) — General Administration of Passports, Immigration & Nationality
    4. `nosi` (`nosi.gov.eg`) — Insurance Number Lookup/Registration, Pension Payment Channel/Lookup
    5. `cairo` (`cairo.gov.eg`) — Official Driving License Renewal Guide
    6. `mol` (`labour.gov.eg`) — Ministry of Labour Q&A PDF (Employment Certificate / كعب العمل; RTL Arabic PDF reading order fixed in `pdf_extractor.py`)
    7. `eta` (`eta.gov.eg`) — Egyptian Tax Authority (FAQ, Tax Offices, Income Tax Laws, VAT Laws)
    8. `cpa` (`cpa.gov.eg`) — Consumer Protection Agency (How to File a Complaint, Track Complaint, Hotline 19588, Branches)

---

## 3. Production AI, Hybrid Retrieval & Safety Architecture
- **Hybrid Retrieval (`RETRIEVAL_MODE=hybrid`):** BM25 + baked `118 MB` INT8 ONNX `intfloat/multilingual-e5-small` (`ONNX_E5_VERIFIED_DIM=384`, zero startup download) over `pgvector 0.8.7` + Reciprocal Rank Fusion + strict authority routing.
- **Cloud LLM (`ca-haqi-ollama-demo`):** `qwen3.5:2b-q4_K_M` (`2.0 vCPU / 4.0 GiB`, `minReplicas: 1`, `think: false`, `LLM_CONTEXT_LENGTH=4096`, `LLM_TIMEOUT=120`) with 1 bounded citation-placement repair pass (never weakening `EvidenceValidator`).
- **Question Understanding & Safety:** Non-government out-of-scope detection (`is_out_of_scope=True`), multi-turn follow-up resolution, prompt-injection defense, and strict `Safe Abstention` for personal authenticated data (`NOSI-INSURANCE-PERIODS`).

---

## 4. 100-Question Benchmark & Live Playwright Verification
- **100-Question Reproducible Benchmark (`fe553e7`):** **100 / 100 (`100.0%`)**
  - Supported Egyptian government services (50 questions): **50 / 50 (`100.0%`)**
  - Multi-turn follow-ups & topic changes (15 cases): **15 / 15 (`100.0%`)**
  - Ambiguous clarifications (10 cases): **10 / 10 (`100.0%`)**
  - Unrelated non-government rejection (15 cases): **15 / 15 (`100.0%`)**
  - Live Azure adversarial + prompt injection + new `eta.gov.eg` / `cpa.gov.eg` authorities (10 cases): **10 / 10 (`100.0%`)**
- **Live Playwright Chromium Audit:** `6/6` displayed suggestions passed, Mobile `390px` RTL `overflowX=false` across `/assistant`, `/sources`, `/review`, `CONSOLE_ERRORS=0`, `PAGE_ERRORS=0`.
- **Verification Gates:** `285 passed, 0 failed`, `ruff` clean, Vite build PASS, GitHub Actions CI run `47588940566` = `success`.

---

## 5. Projected Monthly Cost (Azure for Students, Spending Limit Preserved)
- **~\$35–\$48 USD/month** active (within the \$60/month target; no Pay-As-You-Go upgrade or credit card added).
