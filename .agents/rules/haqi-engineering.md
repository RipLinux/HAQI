# HAQI Engineering Rules (Google Antigravity Persistent Rules)

## Model & Inference Rules
- Local acceptance baseline is strictly `qwen3.5:2b-q4_K_M` via Ollama (`http://127.0.0.1:11434/v1`, `LLM_CONTEXT_LENGTH=4096`, `think: false`).
- Do NOT switch local acceptance to Qwen 4B or external APIs unless explicitly requested by the user.
- Measure direct LLM-generated answers separately from verified deterministic fallback responses; never count fallback as LLM PASS.

## Evidence, Grounding & Authority Routing Rules
- Preserve `_is_verified_active_source` verified-only filtering across BM25, semantic `pgvector`, and Hybrid RRF retrieval.
- Preserve `backend/app/services/authority_routing.py` strict intent-to-authority and header-topic routing so unrelated authorities (e.g., NOSI for a Civil Status birth certificate query) can never be retrieved or cited.
- Preserve `backend/app/modules/rag/evidence_coverage.py` claim-slot coverage checks: explicitly state when requested fees, durations, income limits, or requirements are absent from reviewed official sources; never invent values or claim "free"/"0" without evidence.
- Never weaken `EvidenceValidator`, `min_grounding_score`, `min_relevance_score`, or `Safe Abstention` rules.
- Official Government Web Search (`backend/app/modules/search/`) must search ONLY active registered authorities and approved domains, strip PII before any external query, fetch candidates through `secure_fetcher.py` (HTTPS, DNS label-boundary, pinned public IP, SSRF/redirect/size guards), and never treat search snippets as evidence.

## Source & Database Safety Rules
- Never fabricate source approval or auto-approve login walls, CAPTCHAs, empty pages, or deceptive domains.
- Preserve all provisional AI-assisted review disclaimers; never represent provisional AI review as final human/institutional verification.
- Never drop, reset, or overwrite `haqi`, `haqi_dev`, `haqi_acceptance_20261205`, or `backend/haqi_local.db`.

## Git, CI & Azure Safety Rules
- Active branch: `transfer/device-b-acceptance-2026-12-05`. Never push directly to `main`, never force push, never run `git reset` or `git clean`.
- Before every milestone commit: run `pytest`, `ruff`, `npm run build`, `git diff --check`, and secret scan.
- Azure for Students: read-only inspection is allowed; NEVER create paid Azure resources, upgrade to Pay-As-You-Go, or expose subscription IDs/emails without explicit user approval.
- Update `docs/AGENT_HANDOFF.md` at the end of every completed milestone.
