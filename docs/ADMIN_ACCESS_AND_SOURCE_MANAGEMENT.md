# HAQI (حقي) — Administration Access & Source Management Guide

This document provides the verified, production-accurate administrative access procedure, role assignment workflow, secret management rules, and recovery steps for HAQI on Microsoft Azure.

---

## 1. Exact Administrative & Source Review URL

- **Production Admin / Source Review Page:**
  `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review`
- **Direct Document Review Route:**
  `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review/{doc_code}`
- **Backend Admin API Base URL:**
  `https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/api/v1`

> There is **no** `/admin` or `/admin/review` frontend route; all administrative source review, audit inspection, and LLM diagnostics are served through `/review` (`frontend/src/pages/SourceReview.tsx`).

---

## 2. Production Authentication Method (`ADMIN_AUTH_MODE=oidc`)

> **Production administration uses Microsoft Entra ID. No shared administrator key is required.**

Live Azure Container App `ca-haqi-backend-demo` (in resource group `rg-haqi-demo-frc`, `francecentral`) enforces server-side **Microsoft Entra ID (OIDC) Bearer JWT** validation:

| Setting | Verified Production Value |
| --- | --- |
| `ADMIN_AUTH_MODE` | `oidc` |
| **Entra ID App Registration** | `HAQI-Demo-Backend` |
| **Application (Client) ID** | `2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee` |
| **OIDC Audience (`OIDC_AUDIENCE`)** | `api://2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee` |
| **Entra Tenant ID (`OIDC_TENANT_ID`)** | `0bc92751-071a-4e2c-a48b-633206fef374` |
| **Legacy `X-Admin-Key` in Production** | **Disabled** (rejected when `ADMIN_AUTH_MODE=oidc`) |

### Application Roles & Access Matrix

| Role / User Type | Entra App Role Value | Role ID | Allowed Operations |
| --- | --- | --- | --- |
| **HAQI Administrator** | `HAQI.Admin` | `3a30b194-1e6e-4f5c-a8f0-51f384125d11` | All reviewer operations + register authorities (`POST /authorities`), register/ingest documents (`POST /documents`, `/ingest`), LLM diagnostics (`/admin/llm/status`, `/test-connection`), evaluation runs (`/evaluation/run`), validate endpoint (`/validate`). |
| **HAQI Source Reviewer** | `HAQI.Reviewer` | `29eb860e-b1c2-43dd-b4b1-7367eb1f0f67` | Inspect full admin document catalog including archived/rejected audit records (`GET /api/v1/admin/documents`), inspect extraction packages (`GET /documents/{doc_code}/review-package`), submit review decisions (`POST /documents/{doc_code}/reviews`), view/resolve contradictions (`/contradictions`). |
| **Ordinary Citizen** | *(Unauthenticated / Anonymous Cookie)* | — | Public chat (`/chat`, `/chat/stream`), public verified sources (`/sources`, `GET /api/v1/documents`), public service explorer (`/services`), feedback, and anonymous session management. **Cannot access any admin or review endpoints (`401`/`403`).** |

All role checks are enforced **server-side** in `backend/app/security/auth.py` (`require_admin_principal` and `require_reviewer_principal`) using cryptographically verified Entra ID JWKS signatures, issuer, audience, and `roles` claims. Frontend-only checks or user-supplied role headers are never trusted.

---

## 3. How to Assign or Revoke Admin / Reviewer Roles in Microsoft Entra ID

Only a Microsoft Entra ID **Application Administrator**, **Cloud Application Administrator**, or **Global Administrator** (or the App Registration owner in tenant `0bc92751-071a-4e2c-a48b-633206fef374`) can assign or revoke roles.

### Assigning a Role (Azure Portal)
1. Sign in to the [Azure Portal](https://portal.azure.com).
2. Navigate to **Microsoft Entra ID** → **Enterprise applications**.
3. Search for **`HAQI-Demo-Backend`** (`App ID: 2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee`) and open it.
4. Select **Users and groups** → **+ Add user/group**.
5. Select the authorized team member and assign either **`HAQI Admin`** (`HAQI.Admin`) or **`HAQI Reviewer`** (`HAQI.Reviewer`).
6. Click **Assign**.

### Signing In & Obtaining an Entra ID Bearer Token for `/review`
Once assigned `HAQI.Admin` or `HAQI.Reviewer`:
1. Authenticate via Azure CLI with your assigned Entra ID account:
   ```powershell
   az login --tenant 0bc92751-071a-4e2c-a48b-633206fef374
   ```
2. Request a short-lived Bearer JWT scoped to the HAQI backend audience (never commit or share the output):
   ```powershell
   az account get-access-token --resource api://2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee --query accessToken -o tsv
   ```
3. Open `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review`, paste the short-lived Bearer JWT into the session unlock field (stored strictly in React component memory — never `localStorage`/`sessionStorage`), and click **فتح صفحة المراجعة**.
   - The frontend automatically detects the 3-segment JWT and sends `Authorization: Bearer <token>`.
   - Click **مسح الجلسة وإغلاق المراجعة** when finished.

### Revoking Access
1. Go to **Microsoft Entra ID** → **Enterprise applications** → **`HAQI-Demo-Backend`** → **Users and groups**.
2. Select the user and click **Remove**. Existing short-lived JWTs expire automatically (typically within 60 minutes).

---

## 4. Local Development Admin Key (`ADMIN_API_KEY` — Development Only)

For **local development and automated tests only** (`ADMIN_AUTH_MODE=api_key`), HAQI supports a local `X-Admin-Key` header:
- **Environment Variable:** `ADMIN_API_KEY` (only active when `ADMIN_AUTH_MODE=api_key`; ignored/disabled in production where `ADMIN_AUTH_MODE=oidc`).
- **Local Configuration (`.env`, never committed):**
  ```env
  ADMIN_AUTH_MODE=api_key
  ADMIN_API_KEY=replace-with-your-local-dev-secret
  ```
- **Production Runtime Secrets (Azure Key Vault):**
  - **Key Vault Name:** `kv-haqi-demo-grjjly` (resource group `rg-haqi-demo-frc`, `francecentral`)
  - **Container App Secret References on `ca-haqi-backend-demo`:** `database-url`, `azure-ai-api-key` (no `admin-api-key` secret exists in production because production uses Entra ID OIDC).
  - **Required Azure RBAC Role to inspect/rotate Key Vault secrets:** `Key Vault Secrets Officer` (for rotation) or `Key Vault Secrets User` (for read) on `kv-haqi-demo-grjjly`.
  - **Azure Portal Path:** Azure Portal → Resource groups → `rg-haqi-demo-frc` → `kv-haqi-demo-grjjly` → **Objects** → **Secrets**.

> **CRITICAL SECURITY RULE:** Never write any real API key, Bearer JWT, database password, or `ADMIN_API_KEY` value into `README.md`, Markdown docs, PowerPoint slides, screenshots, source code, `.env.example`, or GitHub commits.

---

## 5. Rejected / Superseded Source Governance & Audit Preservation

- Public endpoints (`GET /api/v1/documents`, `GET /api/v1/services`, `GET /api/v1/services/{slug}`, `GET /api/v1/health`) and `/sources` **strictly exclude** all `rejected`, `superseded`, and `invalid` records.
- Historical provenance and rejection reasons are **preserved non-destructively** in PostgreSQL (`official_documents` + `source_review_events`).
- Authorized reviewers/admins can inspect all historical and rejected records via `/review` (which calls the protected `GET /api/v1/admin/documents` endpoint once authenticated).

---

## 6. Troubleshooting & Safe Access Recovery

| Error | Cause | Safe Resolution |
| --- | --- | --- |
| `HTTP 401 Unauthorized` | Missing/expired Bearer JWT, or passing an `X-Admin-Key` against production (`ADMIN_AUTH_MODE=oidc`) | Re-run `az account get-access-token --resource api://2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee` to obtain a fresh Entra ID token. |
| `HTTP 403 Forbidden` | Authenticated Entra ID user lacks `HAQI.Admin` or `HAQI.Reviewer` role | Assign the required role under **Enterprise applications → HAQI-Demo-Backend → Users and groups** and mint a new token. |
| `HTTP 409 Conflict` on review submit | Document content SHA-256 changed since the review package loaded | Click **إعادة تحميل النسخة الحالية** in `/review` to inspect the updated text before approving. |
| Lost Admin Access | All assigned `HAQI.Admin` users removed | A tenant **Global Administrator** or **Application Administrator** re-assigns `HAQI.Admin` on `HAQI-Demo-Backend` in Entra ID; no database reset or hardcoded backdoor is ever used. |
