# HAQI (حقي) — AI & RAG Architecture Documentation

This document explains HAQI's retrieval, Arabic language understanding, LLM selection, grounding verification, Safe Abstention policy, and conversational intelligence.

---

## 1. End-to-End RAG Design Philosophy

HAQI is built on a **Verified-Evidence-Only** contract:
- **Zero Uncited Claims**: Every factual statement about Egyptian government procedures, documents, fees, eligibility, or timelines must be backed by a retrieved official `.gov.eg` chunk `[E#]`.
- **Safe Abstention Over Hallucination**: When verified official evidence does not cover a question (e.g., private bank loans, foreign visas, unindexed local fees, or non-government topics), HAQI explicitly abstains and directs the user to official channels rather than guessing.
- **No Silent Fallback Inflation**: Deterministic fallback responses are explicitly tagged and never counted as direct LLM generations in evaluations.

---

## 2. Arabic Text Normalization & Egyptian Dialect Understanding

Egyptian citizens rarely type formal statutory titles. HAQI applies a multi-layer Arabic preprocessing pipeline (`backend/app/modules/rag/`):
1. **Orthographic Normalization**: Unifies Alef variants (`أ/إ/آ → ا`), Teh Marbuta (`ة → ه`), Yeh/Alef Maksura (`ى → ي`), removes diacritics (*tashkeel*) and tatweel.
2. **Colloquial-to-Official Query Expansion**: Maps common Egyptian dialect expressions to official service concepts:
   - *بطاقة بدل فاقد / تجديد البطاقة* → *بطاقة الرقم القومي — الأحوال المدنية* (`moi` / `khadamatmisr`)
   - *تجديد الباسبور / استخراج جواز سفر* → *جواز السفر — الإدارة العامة للجوازات* (`moi` / `khadamatmisr`)
   - *شهادة ميلاد كمبيوتر* → *شهادة الميلاد المميكنة* (`khadamatmisr` / `moi`)
   - *معاش تكافل وكرامة* → *برنامج تكافل وكرامة — وزارة التضامن الاجتماعي* (`moss`)
   - *التأمينات / الرقم التأميني / المعاش* → *الهيئة القومية للتأمين الاجتماعي* (`nosi`)
   - *شكوى حماية المستهلك* → *جهاز حماية المستهلك* (`cpa`)
   - *رخصة القيادة / مخالفات المرور* → *خدمات المرور* (`moi` / `khadamatmisr`)
3. **Multi-Turn Follow-Up Resolution**: Detects elliptical follow-ups (*"والأوراق المطلوبة إيه؟"*, *"طب والرسوم؟"*, *"فين أقدم؟"*) and inherits the active service & authority context from the current `chat_sessions` history.

---

## 3. Hybrid Retrieval (`BM25 + INT8 ONNX E5 + pgvector + RRF`)

`RETRIEVAL_MODE=hybrid` combines lexical precision with multilingual semantic recall:

| Component | Implementation | Role |
| --- | --- | --- |
| **Lexical Retriever** | Arabic-normalized BM25 over `service_chunks` | High precision for exact law numbers, form names, and official terms |
| **Semantic Encoder** | Baked `118 MB` INT8 ONNX `intfloat/multilingual-e5-small` (`384`-dim, `query:` / `passage:` prefixes) | High recall for Egyptian colloquial phrasing and paraphrased questions |
| **Vector Index** | PostgreSQL 16 + `pgvector 0.8.7` (`document_embeddings`) | Cosine similarity search over `234` active 384-dim verified embeddings |
| **Rank Fusion** | Reciprocal Rank Fusion (`RRF`) | Combines lexical and semantic rankings without fragile score calibration |
| **Measured Retrieval Latency** | `210–250 ms` on live Azure Container App | Includes query embedding (or cache hit) + PostgreSQL hybrid query |

---

## 4. Strict Authority Routing & Verified-Only Filtering

Before any chunk reaches the LLM prompt:
1. **`_is_verified_active_source`**: Enforces that the parent `official_documents` row has `source_status == "verified"`, `verification_status == "approved"`, and belongs to an `is_active == True` `government_authorities` record.
2. **`chunk_matches_intent_authority` (`backend/app/services/authority_routing.py`)**: Prevents cross-authority bleed (e.g., preventing a Social Insurance `nosi` chunk from answering a Civil Status `moi` passport question).
3. **Clarification for Ambiguous Queries**: If a user asks a very broad or ambiguous question (e.g., *"عايز أجدد الرخصة"* without specifying driving vs vehicle vs commercial), HAQI asks a targeted clarifying question or clearly separates the verified options.

---

## 5. LLM Model Selection & Production Benchmark

HAQI supports `LLM_MODE=api` (Azure AI / OpenAI-compatible), `LLM_MODE=local` (Ollama), and `LLM_MODE=disabled` (deterministic mode).

### Production Upgrade: `qwen3.5:2b-q4_K_M` (CPU) → Azure AI `gpt-4.1-mini` (`2025-04-14`)

| Metric | Previous (`qwen3.5:2b-q4_K_M` CPU) | Final Production (`gpt-4.1-mini`) | Improvement |
| --- | --- | --- | --- |
| **Direct Inference Mean Latency** | `12.15 s` | **`1.64 s`** | **7.4× faster** |
| **Time to First Token (TTFT)** | `9.12 s` | **`1.53 s`** | **6.0× faster** |
| **Generation Throughput** | `8.5 tok/s` | **`71.3 tok/s`** | **8.4× faster** |
| **Live Azure E2E Fresh Mean** | `14.69 s` (`P95 21.50 s`) | **`2.23 s`** (warm process) | **6.6× faster** |
| **Live Azure E2E Cached Mean** | — | **`0.96 s`** (`hit = 1.0`) | Sub-second repeat |
| **Live Browser Direct LLM Pass** | Occasional timeout/fallback | **12/12 direct LLM (`0` fallbacks)** | 100% direct |
| **Local Standby Baseline** | `qwen3.5:2b-q4_K_M` (`minReplicas: 0`) | Preserved at `$0` idle | Zero lock-in |

---

## 6. Evidence Validation & Safe Abstention (`EvidenceValidator`)

Every generated answer passes through `backend/app/modules/rag/evidence_coverage.py` and `EvidenceValidator`:
1. **Per-Sentence `[E#]` Verification**: Checks that factual sentences cite valid evidence IDs present in the retrieved context (`[E1]`, `[E2]`, …).
2. **Numeric & Fee Guard**: Prevents the model from fabricating fees (e.g., claiming *"مجاناً"* or inventing EGP amounts) not explicitly stated in the cited evidence.
3. **Safe Abstention Trigger**: If retrieved evidence is empty, below threshold, or fails grounding checks, HAQI returns a transparent Arabic Safe Abstention response explaining that no verified official document in the current registry covers that specific detail.

---

## 7. Bounded In-Process Caching

`backend/app/services/cache.py` provides two bounded, TTL-evicted caches:
- **`query_embedding_cache`**: Caches 384-dim ONNX E5 query embeddings so repeated or similar queries avoid re-running ONNX inference.
- **`public_answer_cache`**: Caches verified single-turn public responses keyed by normalized query, retrieval mode, and active model ID (strictly bypassing private/multi-turn sessions and mock test providers).
