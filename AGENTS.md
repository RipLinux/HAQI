# AGENTS.md — HAQI (حقي) Primary AI Engineering Agent Guide

This repository (`RipLinux/HAQI`) is managed inside Visual Studio Code by **Google Antigravity** as the primary AI engineering agent.

## 1. Repository & Branch Identity
- **Workspace**: `D:\my-files\Courses\DEPI,AMIT,Microsoft Machine Learning Course\final-project\HAQI`
- **GitHub Remote**: `https://github.com/RipLinux/HAQI.git`
- **Active Development Branch**: `transfer/device-b-acceptance-2026-12-05`
- **Protected Branch**: `main` (**never push directly to `main`**)
- **Primary Architecture**: React + TypeScript + Vite RTL frontend (`frontend/`), FastAPI backend (`backend/main.py`), PostgreSQL 16 + `pgvector` (`alembic` head `9e2f4a7c8b10`), Hybrid BM25 + `intfloat/multilingual-e5-small` (RRF), Official Government Web Search (`backend/app/modules/search/`), Strict Authority Routing (`backend/app/services/authority_routing.py`), and Evidence-Only Coverage (`backend/app/modules/rag/evidence_coverage.py`).

## 2. Permanent Engineering Rules (Non-Negotiable)
1. **Local Model Baseline**: Use **`qwen3.5:2b-q4_K_M`** via local Ollama (`http://127.0.0.1:11434/v1`, `LLM_CONTEXT_LENGTH=4096`, `think: false`) for all current local acceptance tests. Do **not** use Qwen 4B or paid external LLM APIs in the current acceptance configuration.
2. **Verified-Only Evidence**: Preserve strict verified-only source filtering (`_is_verified_active_source`), authority routing (`chunk_matches_intent_authority`), per-sentence `[E#]` citation validation, and `Safe Abstention`. Never weaken `EvidenceValidator` or grounding thresholds merely to inflate answer counts.
3. **Evidence-Only Answering**: Never invent government fees, processing durations, required documents, eligibility conditions, income limits, fines, dates, or office locations. Never claim a service is free or `0` without explicit evidence. Never count deterministic fallback as a direct LLM PASS.
4. **Source Integrity**: Never fabricate source approval, never auto-approve unverified domains, login walls, or empty extractions, and preserve the explicit provisional AI-assisted review disclaimer (`PROVISIONAL AI-ASSISTED APPROVAL FOR HAQI MVP ACCEPTANCE TESTING ONLY...`).
5. **Database & Data Safety**: Never drop, reset, or overwrite `haqi`, `haqi_dev`, `haqi_acceptance_20261205`, or `backend/haqi_local.db`. Always back up and verify checksums before running migrations.
6. **Secrets & Credentials**: Never commit `.env`, API keys, passwords, `ADMIN_API_KEY`, SQLite databases, backups, model weights, or personal citizen records. Never print Azure subscription IDs or personal identity emails in public reports.

## 3. Git & Milestone Automation Workflow
- Work exclusively on `transfer/device-b-acceptance-2026-12-05`. Never run `git reset`, `git clean`, or `git push --force`.
- At each completed milestone:
  1. Run `.venv\Scripts\pytest.exe backend/tests -q`, `.venv\Scripts\ruff.exe check backend`, `cd frontend && npm run build`, and `git diff --check`.
  2. Scan staged diffs for secrets or sensitive data.
  3. Stage only reviewed files explicitly and create **one consolidated logical commit** per milestone.
  4. Push to `origin transfer/device-b-acceptance-2026-12-05`, verify remote SHA and GitHub Actions CI status, and update `docs/AGENT_HANDOFF.md`.
- **Approval Gate**: Before committing changes to production deployment config, database migrations, authentication, security policies, or creating any paid Azure resources, present the exact impact/cost estimate and wait for explicit user approval.

## 4. Key Documentation Map
- **Session Handoff (Read First)**: `docs/AGENT_HANDOFF.md`
- **Persistent Rules**: `.agents/rules/haqi-engineering.md`
- **Acceptance Report**: `docs/DEVICE_B_ACCEPTANCE_REPORT.md`
- **Azure Migration & Cost Assessment**: `docs/AZURE_MIGRATION_ASSESSMENT.md`
- **Team Handbook (13 Chapters, Arabic-First)**: `docs/team-handbook/README.md`
