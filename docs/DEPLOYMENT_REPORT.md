# HAQI — Live Azure Production Deployment & Acceptance Report

> **Last Verified:** 2026-12-06 | **Environment:** Azure Container Apps (`rg-haqi-demo-frc`) | **Subscription:** Azure for Students (`Enabled`, spending limit preserved, no Pay-As-You-Go upgrade)

---

## 1. Live Application URLs (Verified HTTPS)
- **Frontend (Arabic RTL Web App):** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
- **Assistant Page:** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/assistant
- **Official Sources Catalog:** https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/sources
- **Backend API (FastAPI):** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io
- **Health Endpoint:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1/health
- **Readiness Endpoint:** https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1/ready

---

## 2. Production Retrieval & LLM Architecture
- **Active Retrieval Mode:** **`RETRIEVAL_MODE=hybrid`** (BM25 + real ONNX Runtime `intfloat/multilingual-e5-small` `384`-dim semantic vector search over Azure PostgreSQL `pgvector 0.8.7` + Reciprocal Rank Fusion + strict authority routing).
- **Embedding Runtime:** Official `intfloat/multilingual-e5-small` INT8 ONNX (`118 MB`) + `tokenizer.json` (`17 MB`) baked directly into `backend/Dockerfile` (`ONNX_E5_MODEL_DIR=/app/models/e5-onnx`, zero startup download, build-time verified `ONNX_E5_VERIFIED_DIM=384`).
- **Active Cloud LLM:** `qwen3.5:2b-q4_K_M` (`1.95 GB`, `think: false`, `LLM_CONTEXT_LENGTH=4096`, `LLM_TIMEOUT=120`) running on `ca-haqi-ollama-demo` (`francecentral`, `2.0 vCPU / 4.0 GiB`, `minReplicas: 1`, `maxReplicas: 1`).

---

## 3. Verified Official Government Knowledge Base (Live Azure PostgreSQL)
- **Total Official Documents in DB:** **47** (**42 verified & approved** under `owner_authorized_automated_verification`, **5 restricted/duplicate** kept unapproved)
- **Total Indexed Chunks:** **115** (**101 verified chunks** with **101 `intfloat/multilingual-e5-small` 384-dim embeddings** in `pgvector`)
- **6 Registered Official Egyptian Authorities:**
  1. **مركز خدمات مصر (`khadamatmisr.gov.eg`):** 32 verified official service documents covering National ID (renewal, first-time, damaged, data update, approval, fines), Birth Certificate (first-time, reissue), Family Record, Marriage & Death Certificates, Driving License Replacement, Traffic Fines & Clearance Certificate, Passports & Travel Movement, Express Criminal Record (فيش جنائي), 10 Notary/Contracts services, and Social Insurance services.
  2. **محافظة القاهرة (`cairo.gov.eg`):** `CAIRO-DRIVING-RENEW` — Official Driving License Renewal Guide (`2` chunks, `1,416` Arabic chars).
  3. **وزارة العمل المصرية (`labour.gov.eg`):** `MOL-QA-GUIDE-PDF` — Official Ministry of Labour Q&A PDF (`49` chunks, `33,159` Arabic chars, covering شهادة القيد / كعب العمل).
  4. **وزارة التضامن الاجتماعي (`moss.gov.eg`):** `PILOT-MOSS-1` — Takaful & Karama (`5` chunks, `3,040` Arabic chars).
  5. **الإدارة العامة للجوازات (`moi.gov.eg`):** `MOI-PASSPORT-2025-V2` — Official Passport Issuance & Fees (`2` chunks, `1,241` Arabic chars).
  6. **الهيئة القومية للتأمين الاجتماعي (`nosi.gov.eg`):** 4 official sources (`NOSI-INSURANCE-NUMBER-LOOKUP`, `NOSI-INSURANCE-NUMBER-REGISTRATION`, `NOSI-PENSION-PAYMENT-CHANNEL`, `NOSI-PENSION-PAYMENT-LOOKUP`, `7` chunks, `3,772` Arabic chars).

---

## 4. Live Playwright Chromium End-to-End Acceptance Results
Tested directly through `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/assistant` in headless Chromium:
- **RTL & Hygiene:** `dir="rtl"`, `hasLocalhost=false`, **`CONSOLE_ERRORS=0`**, **`PAGE_ERRORS=0`**, **`89`** official `.gov.eg` links rendered on `/sources`.
- **Displayed Frontend Suggestions:** **6 / 6 PASSED (`100%`)** — zero abstentions, every suggestion returned verified official `.gov.eg` citations:
  1. `عايز أجدد بطاقتي، محتاج إيه؟` → `KM-NID-RENEW` (`khadamatmisr.gov.eg/node/61`)
  2. `إزاي أطلع شهادة ميلاد لابني؟` → `KM-BIRTH-FIRST` (`khadamatmisr.gov.eg/node/7`)
  3. `القيد العائلي بيتطلب منين؟` → `KM-FAMILY-RECORD` (`khadamatmisr.gov.eg/node/66`, live Qwen 2B generated)
  4. `إيه الأوراق المطلوبة عشان أعمل توكيل؟` → `KM-NOTARY-LITIGATION` + `MOJ-NOTARY-2025-V1` (`khadamatmisr.gov.eg`, live Qwen 2B generated)
  5. `إزاي أقدم على تكافل وكرامة؟` → `PILOT-MOSS-1` (`moss.gov.eg`)
  6. `إزاي أجدد رخصة القيادة؟` → `CAIRO-DRIVING-RENEW` (`cairo.gov.eg`, live Qwen 2B generated)
- **Additional Section 13 Services:** **4 / 4 PASSED (`100%`)** (`NOSI-INSURANCE-NUMBER-LOOKUP`, `NOSI-PENSION-PAYMENT-CHANNEL`, `MOL-QA-GUIDE-PDF` كعب العمل, `NOSI-PENSION-PAYMENT-LOOKUP`).
- **Unsupported Query Safety Check:** `إزاي أفتح حساب بنكي في سويسرا؟` safely refused to answer (`clarification_needed`, `0` citations, zero cross-authority leakage).

---

## 5. Projected Monthly Cost (Azure for Students)
- **Active Demo Configuration:** **~\$35–\$48 USD/month** (well within the \$60/month engineering target; spending limit preserved, no Pay-As-You-Go upgrade).
  - `PostgreSQL Flexible Server Standard_B1ms`: ~\$16.09/mo
  - `ACR Basic`: \$5.00/mo
  - `ca-haqi-ollama-demo` (`2.0 vCPU / 4.0 GiB`, `minReplicas=1`): ~\$14–\$25/mo
  - `ca-haqi-backend-demo` (`minReplicas=0`), `ca-haqi-frontend-demo` (`minReplicas=0`), Key Vault, Blob Storage, Monitor: <\$2/mo
