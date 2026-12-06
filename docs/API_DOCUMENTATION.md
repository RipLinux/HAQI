# HAQI (حقي) — API Documentation

The HAQI backend is a **FastAPI** application (`backend/main.py`) exposing **28 REST & SSE endpoints**. Interactive OpenAPI documentation is available at `/docs` (Swagger UI) and `/openapi.json` in development environments.

**Production Base URL**: `https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io`

---

## 1. Authentication & Security Headers

| Access Tier | Endpoints | Mechanism |
| --- | --- | --- |
| **Public Citizen API** | `/api/v1/health`, `/ready`, `/chat`, `/chat/stream`, `/sessions`, `/services`, `/feedback` | Anonymous HTTP-only cookie (`haqi_anonymous`) + rate limiting (`60 req/min`) |
| **Admin / Reviewer API** | `/api/v1/admin/*`, `/api/v1/authorities` (POST), `/api/v1/documents` (POST), `/reviews`, `/validate`, `/contradictions`, `/evaluation/*` | `ADMIN_AUTH_MODE=oidc` (`Authorization: Bearer <Entra-JWT>` with `HAQI.Admin` / `HAQI.Reviewer` roles) or `ADMIN_AUTH_MODE=api_key` (`X-Admin-API-Key`) |

---

## 2. Complete Endpoint Reference (28 Routes)

### Health & System Status
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Root service metadata and status banner |
| `GET` | `/api/v1/health` | Liveness probe (returns app status, version, retrieval & LLM mode) |
| `GET` | `/api/v1/ready` | Readiness probe verifying PostgreSQL + `pgvector` connectivity |

### Citizen Chat & RAG
| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/chat` | Synchronous grounded Arabic Q&A with `[E#]` citations, confidence, and Safe Abstention |
| `POST` | `/api/v1/chat/stream` | Server-Sent Events (`text/event-stream`) streaming tokens + structured citation payload |

### Users & Anonymous Sessions
| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/sessions` | Create a new anonymous citizen chat session |
| `GET` | `/api/v1/sessions/{session_id}` | Retrieve session message history (scoped to caller's anonymous identity) |
| `DELETE` | `/api/v1/sessions/{session_id}` | Permanently delete a citizen chat session |
| `POST` | `/api/v1/identity/rotate` | Rotate the anonymous citizen cookie token |
| `POST` | `/api/v1/identity/logout` | Clear anonymous cookie and invalidate current anonymous identity |

### Government Services Explorer
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/services` | List verified Egyptian government services and official `.gov.eg` catalog entries |
| `GET` | `/api/v1/services/{service_slug}` | Retrieve detailed verified guidance and official links for a specific service |
| `POST` | `/api/v1/services/{service_slug}/check-eligibility` | Check evidence-grounded eligibility conditions for a supported service |

### Official Authorities & Document Governance
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/authorities` | List registered Egyptian government authorities and official domains |
| `POST` | `/api/v1/authorities` | Register a new official `.gov.eg` authority *(Admin)* |
| `GET` | `/api/v1/documents` | List active public official documents (excludes `rejected`/`superseded` records; supports `?verified_only=true`) |
| `GET` | `/api/v1/admin/documents` | List full document catalog including archived/rejected audit records *(Reviewer/Admin)* |
| `POST` | `/api/v1/documents` | Register a new candidate `.gov.eg` document *(Admin)* |
| `POST` | `/api/v1/documents/{doc_code}/ingest` | Fetch, extract, chunk, and embed an official document *(Admin)* |
| `GET` | `/api/v1/documents/{doc_code}/review-package` | Retrieve full extracted text, metadata, and diff for human review *(Reviewer/Admin)* |
| `POST` | `/api/v1/documents/{doc_code}/reviews` | Submit an `approved` or `rejected` review decision with audit notes *(Reviewer/Admin)* |

### LLM Diagnostics, Validation & Evaluation
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/admin/llm/status` | Inspect active LLM provider, model ID, and configuration status *(Admin)* |
| `POST` | `/api/v1/admin/llm/test-connection` | Run a live connectivity check against the configured LLM endpoint *(Admin)* |
| `POST` | `/api/v1/validate` | Run `EvidenceValidator` directly on a candidate answer and evidence set *(Admin)* |
| `GET` | `/api/v1/contradictions` | List flagged contradictions across official documents *(Reviewer/Admin)* |
| `POST` | `/api/v1/contradictions/{flag_id}/resolve` | Mark a contradiction flag as resolved with reviewer notes *(Reviewer/Admin)* |
| `POST` | `/api/v1/feedback` | Submit citizen helpfulness feedback on a specific assistant message |
| `POST` | `/api/v1/evaluation/run` | Trigger an automated RAG evaluation suite run *(Admin)* |
| `GET` | `/api/v1/evaluation/report` | Retrieve the latest persisted evaluation metrics *(Admin)* |

---

## 3. Example Request & Response (`POST /api/v1/chat`)

### Request
```json
{
  "message": "إزاي أطلع بطاقة رقم قومي بدل فاقد؟",
  "session_id": null
}
```

### Response (Abbreviated)
```json
{
  "session_id": "a7f3c9d1-...",
  "answer": "لاستخراج بطاقة رقم قومي بدل فاقد عبر بوابة مصر الرقمية أو الأحوال المدنية، يتطلب التقديم بيانات البطاقة المفقودة واستيفاء الطلب الرسمي [E1]...",
  "abstained": false,
  "citations": [
    {
      "evidence_id": "E1",
      "doc_code": "KHADAMATMISR-NID-REPLACEMENT",
      "title_ar": "استخراج بطاقة رقم قومي بدل فاقد",
      "authority_code": "khadamatmisr",
      "source_url": "https://digital.gov.eg/..."
    }
  ],
  "generation_mode": "llm",
  "model": "gpt-4.1-mini",
  "cache_hit": false
}
```

### Streaming SSE (`POST /api/v1/chat/stream`)
Emits standard `text/event-stream` frames (`data: {"type": "token", "content": "..."}`) followed by a final `data: {"type": "done", ...}` event containing verified citations, `abstained`, and timing telemetry.
