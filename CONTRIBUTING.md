# Contributing to HAQI (حقي)

Thank you for contributing to HAQI. Please follow these engineering, safety, and quality rules to keep the repository clean, secure, and strictly grounded in verified Egyptian official sources.

## Branch & Git Workflow

1. **Protected Branch**: Never push directly to `main`. All active work is developed on feature or release branches and merged via Pull Request after CI passes.
2. **Focused Commits**: Use clear, conventional commit messages such as `feat(rag): improve Arabic synonym routing`, `docs(api): update streaming response schema`, or `fix(ui): align RTL citation badges`.
3. **Clean Working Tree**: Never commit `.env`, SQLite databases, model weights, backup dumps, scratch scripts, or personal data.

## Non-Negotiable Engineering & Safety Rules

1. **Verified-Only Evidence**: Never weaken `_is_verified_active_source`, `chunk_matches_intent_authority`, `EvidenceValidator`, or `Safe Abstention` thresholds to artificially inflate answer rates.
2. **Zero Hallucinated Government Facts**: Never hardcode or invent government fees, processing durations, fines, eligibility thresholds, or office locations without an approved `.gov.eg` source.
3. **Source Governance**: Only official `.gov.eg` domains belonging to registered authorities may be approved. Login walls, empty pages, and third-party blogs must be rejected.
4. **Secret Hygiene**: Never commit API keys, database passwords, Azure subscription IDs, or real tokens. Use `.env.example` with placeholders only.

## Pre-PR Verification Checklist

Before opening a Pull Request, run all local quality gates:

```powershell
.\.venv\Scripts\pytest.exe backend/tests -q
.\.venv\Scripts\ruff.exe check backend
cd frontend && npm run build
git diff --check
```

Ensure all tests pass, `ruff` reports zero issues, the Vite production build succeeds, and any API/schema changes are reflected in `docs/API_DOCUMENTATION.md` and `docs/DATABASE_DOCUMENTATION.md`.
