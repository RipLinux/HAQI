# HAQI (حقي) — System Architecture

This document describes the end-to-end technical architecture of HAQI across its frontend, FastAPI backend, hybrid RAG & verification pipeline, ingestion governance workflow, and Microsoft Azure production deployment.

---

## 1. High-Level System Architecture

```mermaid
flowchart TB
    subgraph Client["Citizen & Reviewer Clients (Arabic RTL)"]
        WEB["React + TypeScript + Vite SPA\n(Desktop & Mobile 390px RTL)"]
    end

    subgraph AppTier["Application Tier (Azure Container Apps - francecentral)"]
        FE["Frontend Container\nNginx + Static Vite Bundle\nProxy /api/v1 -> Backend"]
        BE["FastAPI Backend\nUvicorn + Rate Limiter + RBAC/OIDC"]
    end

    subgraph AITier["AI, Retrieval & Safety Engine"]
        CACHE["Bounded In-Process Cache\nquery_embedding_cache + public_answer_cache"]
        CONV["Conversational Context &\nEgyptian Dialect Normalizer"]
        RET["Hybrid Retriever\nBM25 + INT8 ONNX E5 (384-d) + RRF"]
        ROUTE["Strict Authority Router &\nVerified-Only Filter"]
        LLM["Azure AI gpt-4.1-mini\n(LLM_MODE=api via Key Vault)"]
        FALLBACK["Standby Ollama\nqwen3.5:2b-q4_K_M (0 replicas)"]
        VAL["EvidenceValidator\nPer-Sentence [E#] + Safe Abstention"]
    end

    subgraph DataTier["Data & Governance Tier"]
        PG[("Azure PostgreSQL 16\n+ pgvector 0.8.7\n13 Tables, 41 Indexes")]
        KV["Azure Key Vault\nEncrypted Secrets"]
        GOV["Official .gov.eg Portals\n8 Registered Authorities"]
    end

    WEB --> FE --> BE
    BE --> CACHE
    BE --> CONV --> RET --> PG
    RET --> ROUTE --> LLM
    ROUTE -.-> FALLBACK
    LLM --> VAL --> BE
    BE --> KV
    GOV -->|Verified Ingestion Pipeline| PG
```

---

## 2. Chat Request Lifecycle (Sync & SSE Streaming)

```mermaid
sequenceDiagram
    actor Citizen
    participant UI as React RTL Frontend
    participant API as FastAPI (/api/v1/chat & /stream)
    participant Cache as Bounded Cache
    participant Ret as Hybrid Retriever (BM25 + E5)
    participant DB as PostgreSQL + pgvector
    participant LLM as Azure AI gpt-4.1-mini
    participant Val as EvidenceValidator

    Citizen->>UI: Ask Arabic question (MSA or Egyptian dialect)
    UI->>API: POST /api/v1/chat/stream (with anonymous cookie)
    API->>API: Rate-limit check & session lookup
    API->>Cache: Check public_answer_cache (single-turn public queries)
    alt Cache Hit
        Cache-->>API: Cached verified response + citations
        API-->>UI: Stream SSE events (~0.96 s)
    else Cache Miss
        API->>API: Resolve follow-up context & intent authority
        API->>Ret: Normalize Arabic + compute INT8 ONNX E5 (384-d)
        Ret->>DB: Lexical BM25 + pgvector cosine search (verified+approved only)
        DB-->>Ret: Ranked chunks + official source URLs
        Ret->>API: RRF-fused & authority-routed evidence [E1..Ek]
        alt No Verified Evidence / Out of Scope
            API-->>UI: Safe Abstention response (no fabricated facts)
        else Verified Evidence Available
            API->>LLM: Prompt with strict evidence-only rules + [E#] blocks
            LLM-->>API: Grounded Arabic draft with [E#] citations
            API->>Val: Verify every factual sentence against [E#] evidence
            Val-->>API: Validated answer + structured citations + confidence
            API->>DB: Persist chat_messages & telemetry
            API->>Cache: Store in public_answer_cache
            API-->>UI: Stream SSE tokens + final metadata (~2.23 s)
        end
    end
```

---

## 3. Hybrid RAG & Grounding Lifecycle

```mermaid
flowchart LR
    Q["User Query\n(Egyptian Dialect / MSA)"] --> NORM["Arabic Normalization\n(Alef/Teh/Yeh + Colloquial Synonyms)"]
    NORM --> LEX["BM25 Lexical Scoring\n(service_chunks)"]
    NORM --> EMB["INT8 ONNX E5-small\n(384-dim query vector)"]
    EMB --> VEC["pgvector Cosine Search\n(document_embeddings)"]
    LEX --> RRF["Reciprocal Rank Fusion\n(RRF Score Merge)"]
    VEC --> RRF
    RRF --> AUTH["Authority Router &\n_is_verified_active_source"]
    AUTH --> GEN["gpt-4.1-mini Generation\n(Evidence-Only Prompt)"]
    GEN --> VALID["EvidenceValidator\nPer-Sentence [E#] Check"]
    VALID -->|Pass| ANS["Verified Arabic Answer\n+ Clickable .gov.eg Citations"]
    VALID -->|Insufficient Evidence| ABS["Safe Abstention\n(Transparent Refusal)"]
```

---

## 4. Official Source Ingestion & Governance Lifecycle

```mermaid
flowchart TD
    SEED["Official .gov.eg URL / Sitemap"] --> CHECK["Domain Allowlist Check\n(Active Registered Authority Only)"]
    CHECK -->|Non-.gov.eg or Unregistered| BLOCK["Blocked / Rejected"]
    CHECK -->|Valid .gov.eg| FETCH["HTTPS Fetch + Content Extraction\n(Login-Wall & Empty-Page Guard)"]
    FETCH --> VER["Create document_content_versions\n(SHA-256 hash + diff check)"]
    VER --> CHUNK["Arabic Chunking (service_chunks)\n+ 384-dim E5 Embeddings"]
    CHUNK --> REV["Human / Provisional Review Queue\n(/api/v1/documents/{doc_code}/review-package)"]
    REV -->|Approved| LIVE["source_status=verified\nverification_status=approved\n(Active in RAG Retrieval)"]
    REV -->|Rejected / Stale| ARCH["Excluded from Retrieval\n(Audit Trail Preserved in source_review_events)"]
```

---

## 5. Microsoft Azure Production Deployment Topology

```mermaid
flowchart TB
    subgraph Internet["Public Internet (HTTPS / TLS 1.2+)"]
        USERS["Citizens & Reviewers"]
    end

    subgraph RG["Azure Resource Group (rg-haqi-demo)"]
        subgraph FRC["Region: francecentral"]
            ACR["Azure Container Registry\nacrhaqidemogrjjly\n(:aaa0cf8 images)"]
            CAE["Azure Container Apps Environment"]
            CA_FE["ca-haqi-frontend-demo\nReact + Nginx (0.5 vCPU, 1 GiB)"]
            CA_BE["ca-haqi-backend-demo\nFastAPI + INT8 ONNX E5 (1 vCPU, 2 GiB)"]
            CA_OL["ca-haqi-ollama-demo\nStandby Qwen 2B (minReplicas: 0, $0 idle)"]
            AI["Azure AI Services\nai-haqi-demo-frc\ngpt-4.1-mini (2025-04-14)"]
            KV["Azure Key Vault\nDATABASE_URL, LLM_API_KEY, ADMIN_API_KEY"]
            LOG["Log Analytics Workspace\nStructured Telemetry & Diagnostics"]
        end

        subgraph ESP["Region: spaincentral"]
            PG["Azure Database for PostgreSQL 16\npg-haqi-demo-esp-grjjly\nFlexible Server + pgvector 0.8.7"]
        end
    end

    USERS --> CA_FE --> CA_BE
    ACR -.->|Image Pull| CA_FE
    ACR -.->|Image Pull| CA_BE
    CA_BE --> AI
    CA_BE -.->|Standby Only| CA_OL
    CA_BE --> PG
    CA_BE --> KV
    CAE --> LOG
```

---

## 6. Architectural Decisions & Trade-offs

| Decision | Choice Made | Why |
| --- | --- | --- |
| **Primary LLM** | Azure AI `gpt-4.1-mini` (`LLM_MODE=api`) | Reduced direct inference from `12.15 s` (CPU Qwen 2B) to `1.64 s` (`71.3 tok/s`) with 12/12 live browser direct-LLM passes and lower monthly Azure cost (~`$22–$25/mo`). |
| **Standby LLM** | Ollama `qwen3.5:2b-q4_K_M` (`minReplicas: 0`) | Preserves local/sovereign fallback readiness at `$0` idle cost. |
| **Embedding Model** | Baked `118 MB` INT8 ONNX `intfloat/multilingual-e5-small` | Zero external embedding API latency/cost, deterministic 384-dim multilingual Arabic vectors inside the backend container. |
| **Vector Store** | PostgreSQL 16 + `pgvector 0.8.7` | Single transactional store for relational governance (`source_review_events`, `chat_sessions`), BM25 text, and 384-dim vector similarity. |
| **Caching** | Bounded in-process TTL/LRU (`backend/app/services/cache.py`) | Cuts repeated public query latency to `0.96 s` without adding Redis infrastructure cost. |
