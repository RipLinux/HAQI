# HAQI (حقي) — Privacy & Data Handling

HAQI is engineered around **privacy by design** so Egyptian citizens can inquire about public services without surrendering personal identity records.

---

## 1. Data Minimization Principles

- **No Mandatory Accounts**: Citizens do not need to register, sign in, or provide an email address or phone number.
- **No National ID / PII Collection**: HAQI never asks for or stores Egyptian National ID numbers, passport numbers, financial details, or civil registry records.
- **Anonymous Session Cookies**: Conversational continuity uses an HTTP-only, `SameSite=Lax`, `Secure` (in production HTTPS) cookie (`haqi_anonymous`) whose token is stored **hashed** in `anonymous_identities` with a 30-day TTL.
- **User-Controlled Reset**: Citizens can rotate their anonymous identity (`POST /api/v1/identity/rotate`), log out (`POST /api/v1/identity/logout`), or delete any chat session (`DELETE /api/v1/sessions/{session_id}`).

---

## 2. External AI & Network Data Boundaries

- **Azure AI Inference (`gpt-4.1-mini`)**: Hosted in `francecentral` under the project's Azure subscription (`ai-haqi-demo-frc`). Only the citizen's current query, minimal recent session turns, and public official `.gov.eg` evidence chunks are sent to the model endpoint.
- **Local Semantic Embeddings**: Query embeddings are computed locally inside the backend container using the baked `118 MB` INT8 ONNX `intfloat/multilingual-e5-small` model — queries are never sent to a third-party embedding API.
- **Official Web Search Privacy**: When sitemap/web search is enabled, fetches are strictly restricted to registered `.gov.eg` domains with minimal sanitized service keywords.

---

## 3. Caching & Session Isolation

- **`public_answer_cache`** only caches single-turn public informational queries keyed by normalized query, retrieval mode, and model ID.
- Multi-turn conversational queries and session-specific messages are isolated per `anonymous_identity_id` and never leaked across citizens.

---

## 4. Storage & Transport Security

- **In Transit**: HTTPS/TLS 1.2+ enforced on all Azure Container Apps ingress endpoints and PostgreSQL connections (`sslmode=require`).
- **Secrets**: Stored exclusively in Azure Key Vault (`DATABASE_URL`, `azure-ai-api-key`, `ADMIN_API_KEY`); zero secrets in Git or frontend assets.
- **Logging**: Structured application logs record latency, retrieval counts, and HTTP status codes without dumping credentials or authorization headers.
