# Security Policy — HAQI (حقي)

## Reporting a Security Vulnerability

If you discover a security vulnerability, exposed secret, authentication bypass, or data-handling defect in HAQI:

1. **Do not open a public GitHub Issue** containing exploit details or sensitive credentials.
2. Report the issue privately via **GitHub Security Advisories** on the repository (`https://github.com/RipLinux/HAQI/security/advisories`) or directly to the repository maintainer through GitHub.
3. Include a clear description of the issue, reproduction steps, affected endpoint or component, and suggested remediation if available.

## Security Architecture & Controls

HAQI implements defense-in-depth across its application, AI pipeline, and cloud deployment:

- **Secrets Management**: Production secrets (`DATABASE_URL`, `LLM_API_KEY`, `ADMIN_API_KEY`) are stored in **Azure Key Vault** and injected as encrypted Azure Container Apps secrets. Secrets are never exposed to the frontend bundle or committed to Git.
- **Transport Encryption**: All public traffic uses HTTPS/TLS via Azure Container Apps ingress; PostgreSQL connections require TLS (`sslmode=require`).
- **Admin RBAC & Authentication**: Administrative and reviewer endpoints support `ADMIN_AUTH_MODE=oidc` (Microsoft Entra ID JWT validation with `HAQI.Admin` and `HAQI.Reviewer` roles) and `ADMIN_AUTH_MODE=api_key` for local development.
- **Anonymous Session Privacy**: Citizen sessions use HTTP-only, `SameSite=Lax`, `Secure` (in production) anonymous cookies with rotation and logout endpoints (`/api/v1/identity/rotate`, `/api/v1/identity/logout`). HAQI does not require national IDs, phone numbers, or personal accounts.
- **Rate Limiting & Abuse Protection**: Public API endpoints enforce configurable rate limiting (`RATE_LIMIT_ENABLED=true`, `RATE_LIMIT_REQUESTS_PER_MINUTE=60`).
- **Domain Allowlist & SSRF Prevention**: Official web ingestion and sitemap search strictly restrict fetches to active registered `.gov.eg` domains, blocking private IP ranges, arbitrary redirects, and untrusted hosts.
- **AI Prompt-Injection & Hallucination Defense**: User input is treated as untrusted query text; retrieved `.gov.eg` chunks are separated in structured evidence blocks, and `EvidenceValidator` enforces per-sentence `[E#]` grounding and Safe Abstention.
