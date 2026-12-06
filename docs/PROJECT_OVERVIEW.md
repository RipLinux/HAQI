# HAQI (حقي) — Project Overview

## 1. Executive Summary

**HAQI (حقي)** is an Arabic-first, **Verified-Evidence-Only Retrieval-Augmented Generation (RAG)** assistant designed to help Egyptian citizens navigate public government services accurately, transparently, and safely.

Citizens routinely face fragmented portals, outdated unofficial blogs, and bureaucratic jargon when trying to understand how to issue or renew a national ID, apply for a passport, check Takaful & Karama eligibility, verify social insurance rules, renew driving licenses, or file consumer protection complaints. Generic LLMs often hallucinate Egyptian government fees, office addresses, required documents, or legal deadlines.

HAQI solves this problem by combining:
1. **Curated Official `.gov.eg` Knowledge Base**: **151 unique verified official documents** (`248` indexed chunks, `234` active 384-dim E5 embeddings) across **8 Egyptian authorities** (`khadamatmisr`, `moss`, `moi`, `nosi`, `cairo`, `mol`, `eta`, `cpa`).
2. **Hybrid Arabic Retrieval (`BM25 + INT8 ONNX E5 + pgvector + RRF`)**: Understands both Modern Standard Arabic and Egyptian colloquial Arabic (*بطاقة بدل فاقد*, *تجديد الباسبور*, *تكافل وكرامة*, *شهادة ميلاد كمبيوتر*).
3. **Strict Authority Routing & Per-Sentence `[E#]` Citation Verification**: Every factual claim is linked to a verified `.gov.eg` source; if evidence is missing, ambiguous, or out of scope, HAQI triggers **Safe Abstention**.
4. **Fast Cloud Production Inference**: Powered by Azure AI **`gpt-4.1-mini`** (`2.23 s` fresh warm E2E mean, `0.96 s` warm cache, `10/10` concurrent users at `0%` error) with a `$0`-idle local Ollama (`qwen3.5:2b-q4_K_M`) standby fallback.

> **Disclaimer:** HAQI is an independent academic and engineering citizen-assistance project referencing official `.gov.eg` sources. It is not affiliated with or endorsed by any Egyptian government ministry.

---

## 2. Problem Statement & Core Objectives

| Challenge for Egyptian Citizens | HAQI Engineering Solution |
| --- | --- |
| Fragmented instructions across dozens of ministry websites | Unified Arabic RTL assistant indexing 8 official `.gov.eg` authorities |
| Unverified social media posts & outdated blogs | Strict `.gov.eg` allowlist + human-in-the-loop review workflow (`verified` + `approved` only) |
| AI hallucinations on fees, fines, and legal conditions | `EvidenceValidator` enforcing per-sentence `[E#]` grounding + **Safe Abstention** |
| Egyptian colloquial phrasing vs formal legal terminology | Arabic normalizer + colloquial synonym expansion + `intfloat/multilingual-e5-small` semantic search |
| Slow CPU-bound LLM inference (`12–21 s`) | Migrated production inference to Azure AI `gpt-4.1-mini` (`~2.23 s` fresh, `0.96 s` cached) + SSE streaming |
| Citizen privacy concerns | Anonymous HTTP-only session cookies; no national ID or personal account required |

---

## 3. Target Users

- **Egyptian Citizens**: Seeking fast, clear, cited Arabic guidance on civil status, social protection, traffic, passports, insurance, labor, taxes, and consumer protection.
- **Content Reviewers & Administrators**: Auditing official `.gov.eg` candidate documents, approving/rejecting versions, and resolving flagged contradictions via `/admin/review`.
- **Academic Evaluators & Engineers**: Inspecting reproducible benchmarks, hybrid retrieval metrics, grounding verification, and cloud IaC deployment.

---

## 4. Production Snapshot (`aaa0cf8`)

- **Live Frontend**: `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io`
- **Live Backend**: `https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io`
- **Verified Authorities**: 8 (`khadamatmisr`, `moss`, `moi`, `nosi`, `cairo`, `mol`, `eta`, `cpa`)
- **Verified Documents**: 151 approved / 156 total cataloged (`5` legacy resolved `rejected`, `0` pending)
- **Automated Tests**: 285 passing backend tests (`pytest`), `ruff` clean, Vite build clean, 100/100 evaluation suite, 12/12 live browser direct-LLM checks.
