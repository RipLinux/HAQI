# HAQI (حقي) — Admin & Source Reviewer Guide

HAQI enforces a **Human-in-the-Loop Governance Workflow** so that no unverified, unofficial, or broken webpage can ever enter the RAG retrieval index.

---

## 1. Administrative Interface & Authentication (`ADMIN_AUTH_MODE`)

- **Verified Production Review URL:** `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review` (and `/review/{doc_code}`).
- **Production Authentication:** Production administration uses Microsoft Entra ID (`ADMIN_AUTH_MODE=oidc`, App Registration `HAQI-Demo-Backend`, Audience `api://2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee`). No shared administrator key is required in production.
- See [Admin Access & Source Management](ADMIN_ACCESS_AND_SOURCE_MANAGEMENT.md) for full Entra ID role assignment, Bearer token login, Key Vault (`kv-haqi-demo-grjjly`), and recovery procedures.

| Mode | Environment | Authentication Mechanism |
| --- | --- | --- |
| `oidc` | **Production (Azure)** | Microsoft Entra ID JWT (`Authorization: Bearer <token>`) enforcing roles `HAQI.Admin` and `HAQI.Reviewer` |
| `api_key` | Local Dev / Tests Only | `X-Admin-Key` header matched against local `.env` `ADMIN_API_KEY` |

- **`HAQI.Reviewer`**: May inspect `/review-package`, submit `approved` / `rejected` decisions on `/reviews`, and resolve `/contradictions`.
- **`HAQI.Admin`**: Full reviewer permissions plus authority registration, document ingestion, LLM diagnostics (`/api/v1/admin/llm/*`), and evaluation runs (`/api/v1/evaluation/run`).

---

## 2. Official Source Approval Workflow

Every official `.gov.eg` document moves through strict lifecycle gates:

1. **Authority Allowlist Check**: Only domains belonging to an active `government_authorities` record (`*.gov.eg`) are accepted.
2. **Ingestion (`POST /api/v1/documents/{doc_code}/ingest`)**: Fetches the official URL, rejects login walls or empty extractions, hashes content (`SHA-256`) into `document_content_versions`, splits Arabic chunks (`service_chunks`), and generates 384-dim E5 embeddings (`document_embeddings`).
3. **Review Inspection (`GET /api/v1/documents/{doc_code}/review-package`)**: Presents the reviewer with the official URL, authority metadata, extracted Arabic text, chunk count, and version diff.
4. **Decision (`POST /api/v1/documents/{doc_code}/reviews`)**:
   - **`approved`**: Sets `verification_status=approved` and `source_status=verified`, making the document live in hybrid retrieval and logging an immutable row in `source_review_events`.
   - **`rejected`**: Keeps the document excluded from retrieval while preserving the audit reason (e.g., broken link, login wall, duplicate, or outdated decree).

---

## 3. Mandatory Approval Criteria

A reviewer must **only approve** a candidate document if:
- The URL is a genuine official Egyptian `.gov.eg` portal matching the registered authority.
- The extracted Arabic content contains real citizen-service instructions (not a 404 page, JavaScript shell, or login form).
- No fabricated fees, unofficial commentary, or third-party blog text is present.
- Provisional academic acceptance approvals explicitly carry the disclaimer:
  `PROVISIONAL AI-ASSISTED APPROVAL FOR HAQI MVP ACCEPTANCE TESTING ONLY — requires formal Egyptian government domain-expert sign-off before official public launch.`

---

## 4. Contradiction Resolution & LLM Monitoring

- **Contradictions (`/api/v1/contradictions`)**: When two official documents state conflicting requirements or fees, reviewers inspect the flag and call `POST /api/v1/contradictions/{flag_id}/resolve` after deprecating the outdated source.
- **LLM Diagnostics (`/api/v1/admin/llm/status` & `/test-connection`)**: Allows admins to verify active model (`gpt-4.1-mini` vs standby Ollama) and endpoint latency without exposing `LLM_API_KEY`.
