# HAQI Device B Hardware Acceptance Report

Date: 2026-12-05

## 1. Hardware & Environment
- OS: Windows 11
- GPU: NVIDIA GeForce RTX 3050 Laptop GPU, 4096 MiB VRAM, driver 621.40
- Python: 3.14.3 (venv available at .venv)
- Node.js: v24.19.0
- Ollama: 0.32.5
- Git branch: transfer/device-b-acceptance-2026-12-05, HEAD 5f72bd3
- Model: qwen3.5:2b-q4_K_M (1.9 GB) — pulled successfully
- /v1/models responds locally without Authorization header — PASS
- GPU detection via nvidia-smi — PASS

## 2. Blocker: Missing Acceptance Database Backup
The runbook requires restoring `haqi_acceptance_20261205.dump` into a new isolated database `haqi_acceptance_20261205`. This backup file is not present on Device B. Per strict rules, PILOT-MOSS-1 data must not be fabricated or seeded. Without the backup, Phase 3 (RAG acceptance), Phase 4 (direct LLM acceptance against backend), Phase 5 (RAG evaluation), and Phase 7 (embedding evaluation) cannot execute against approved data.

## 3. Completed
- Phase 1 (partial): Git, Python, Node, GPU, Ollama verified. Model pulled.
- Phase 2 (partial): Ollama direct inference available; backend/database not configured due to missing backup.

## 4. Required Before MVP Acceptance
- Transfer `haqi_acceptance_20261205.dump` (with SHA256) from Device A to Device B.
- Restore into isolated `haqi_acceptance_20261205` database.
- Configure backend LLM_MODE=local, model qwen3.5:2b-q4_K_M, database URL.
- Run acceptance questions and benchmarks.

## 5. Required Before Production Deployment
- Individual administrator authentication.
- Resolution of additional government authorities.
- Production embedding model selection via controlled comparison.

## 6. Optional Future Improvements
- Fallback model qwen3.5:0.8b evaluation.
- Scenario 2 private-LAN connectivity validation.

## 7. Final Decision
BLOCKED — NO-GO for Device B acceptance phase. The acceptance database backup is unavailable on Device B. No fabricated benchmark or test results were produced. No application source code modified.

## Update 2026-12-05: Database Restore Attempt

The documented backup path `C:\HAQI-transfer\haqi_acceptance_20261205.dump` does not exist on Device B. The archive could not be located in any searched location. Backup integrity verification, restoration, and all data-dependent acceptance phases (Phase 3 RAG, Phase 4 LLM against backend, Phase 5, Phase 7 embedding) remain BLOCKED. No data was fabricated or seeded. No application source code modified.

Final decision remains: BLOCKED / NO-GO pending availability of the acceptance database backup.

---

## Update 2026-12-05 (Single-Machine Environment Recovery & Runtime Validation)

Device A / Device B separation has been canceled; all runtime recovery and validation was executed on this single Windows 11 machine.

### A. Repository Integrity
- Repository root: `D:/my-files/Courses/DEPI,AMIT,Microsoft Machine Learning Course/final-project/HAQI`
- Branch: `transfer/device-b-acceptance-2026-12-05`
- HEAD: `5f72bd3`
- Remote `origin`: `https://github.com/RipLinux/HAQI.git`
- Working tree: clean except this untracked report (`docs/DEVICE_B_ACCEPTANCE_REPORT.md`). No source code, `.env`, or git index modified.

### B. PowerShell & Command Execution
- `powershell.exe`: `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe` (Windows PowerShell `5.1.26100.9818`) — PASS
- `cmd.exe`: `C:\Windows\System32\cmd.exe` — PASS
- Agent command runner restored and verified after PATH fix and restart.

### C. NVIDIA GPU Status (`C:\Windows\System32\nvidia-smi.exe`)
- GPU: `NVIDIA GeForce RTX 3050 Laptop GPU` (WDDM)
- Driver: `621.40` (CUDA UMD `13.5`)
- VRAM: `4096 MiB` total (`0 MiB` used / `3962 MiB` free at idle)
- Idle temperature: `50 °C` (`50.47 °C` CSV), GPU utilization `0%`, memory utilization `0%`.

### D. Ollama Version & Model Availability
- Ollama version: `0.32.5` (listening on `127.0.0.1:11434`)
- Installed local models (`ollama list`):
  - `qwen3.5:2b-q4_K_M` (`1e2d21a4f03a`, `1.9 GB`) — confirmed available
  - `qwen3.5:2b` (`324d162be6ca`, `2.7 GB`)
  - `qwen3.5:4b` (`2a654d98e6fb`, `3.4 GB`)
  - `qwen3.5:9b` (`6488c96fa5fa`, `6.6 GB`)
- No models pulled or downloaded during this run.

### E. Direct Local Arabic Inference (`/api/chat`, `qwen3.5:2b-q4_K_M`)
- Endpoint: `POST http://127.0.0.1:11434/api/chat`
- Options: `stream: false`, `think: false`, `num_ctx: 4096`, `num_predict: 256`, `temperature: 0.1`
- Prompt: `أجب باللغة العربية الفصحى في ثلاث جمل فقط: ما هي بطاقة الرقم القومي المصرية؟ وما الغرض منها؟`
- Result: `HTTP 200`, `think: false` supported (`HAS_HIDDEN_THINKING_FIELD: False`), `done_reason: stop`
- Generated response:
  > بطاقة رقم القومية المصرية عبارة عن وثيقة رسمية تُصدرها وزارة الداخلية.
  > يتم استخدامها لأغراض التحقق من هوية الفرد ومعرفة بياناته الشخصية الأساسية.
  > تُعد هذه البطقة أداة قانونية ضرورية للتعامل مع الخدمات الحكومية والخاصة في مصر.
- Evaluation: Answers the question accurately, stays on-topic with no speculation, and strictly follows the 3-sentence constraint. Two minor Arabic surface typos (`بطاقة رقم القومية`, `البطقة`). Note: Direct generation does **not** prove RAG grounding or citation correctness.
- Timings (cold load):
  - Wall elapsed: `45.599 s` (`total_duration: 45.49 s`)
  - Model load (`load_duration`): `23.805 s`
  - Prompt eval: `37` tokens in `20.556 s`
  - Generation: `60` tokens in `1.101 s` (`54.5 tokens/sec`)
- GPU telemetry:
  - Before inference: `48.31 °C`, `0%` GPU util, `0%` mem util, `0 MiB / 4096 MiB` VRAM
  - After inference: `53.06 °C`, `92%` GPU util, `63%` mem util, `2271 MiB / 4096 MiB` VRAM
  - `ollama ps`: `qwen3.5:2b-q4_K_M`, `1.6 GB` resident, `100% GPU`, context `4096`.

### F. Docker Desktop & Compose Configuration
- Docker Desktop `4.98.0 (245422)` / Engine `29.9.2` running cleanly on context `desktop-linux` (`npipe:////./pipe/dockerDesktopLinuxEngine`).
- Compose stack `haqi` (`compose.yaml`) defines:
  - `postgres` (`pgvector/pgvector:pg16`, port `5432:5432`, volume `haqi_postgres_data`, read-only init mount `./docker/postgres/init/001-enable-pgvector.sql`, healthcheck `pg_isready`). Running healthy (`haqi-postgres-1`).
  - `mlflow` (`docker/Dockerfile.mlflow`, port `5000:5000`, volume `mlflow_data`, healthcheck `/version`). Running healthy (`haqi-mlflow-1`).
  - `backend` (`./backend`, port `8000:8000`, `depends_on` healthy `postgres` and `mlflow`, runs `alembic upgrade head && uvicorn`). Not started yet.
  - `frontend` (`./frontend`, port `5173:5173`, `depends_on: [backend]`). Not started yet.
- Additional pre-existing standalone container: `haqi-postgres` (`pgvector/pgvector:pg16`, port `5433:5432`, volume `haqi_pgdata`, created ~2 hours earlier with `POSTGRES_DB=haqi_dev`). Started safely (`docker start haqi-postgres`) for read-only inspection; no data or volumes modified.

### G. PostgreSQL Connectivity, Database Inventory & PILOT-MOSS-1 Availability
- **`haqi-postgres-1` (Compose `postgres`, port `5432`, PostgreSQL 16.15, volume `haqi_postgres_data`)**:
  - Existing databases: `haqi` (`8367 kB`, extensions `plpgsql 1.0`, `vector 0.8.7`), `postgres` (`7487 kB`).
  - `haqi` contains only 3 retrieval-benchmark tables (`retrieval_keyword_matrix.chunks`, `retrieval_model_comparison_e5.chunks`, `retrieval_model_comparison_minilm.chunks`, 50 rows each). No `public` canonical HAQI tables, no `alembic_version`, no `PILOT-MOSS-1` approved records.
  - Created new isolated acceptance database `haqi_acceptance_20261205` (`7775 kB`) with `vector 0.8.7` enabled (`0` tables — clean target for migrations/onboarding or restore).
- **`haqi-postgres` (standalone, port `5433`, PostgreSQL 16.15, volume `haqi_pgdata`)**:
  - Existing databases: `haqi_dev` (`7329 kB`), `postgres` (`7487 kB`).
  - `haqi_dev` is genuinely empty (`0` tables, no `alembic_version`, only `plpgsql 1.0`). Left untouched.
- **Legacy `backend/haqi_local.db` (SQLite, 733 KB)**:
  - Pre-canonical schema (no `alembic_version`, no `verification_status`, no `source_review_events`, no `document_content_versions`). Contains 11 legacy seed documents; not valid for canonical `PILOT-MOSS-1` acceptance.
- **PILOT-MOSS-1 data availability**:
  - No approved `PILOT-MOSS-1` record or PostgreSQL backup archive (`C:\HAQI-transfer` absent; no `.dump`/`.backup` in repo) exists locally.
  - Required to unblock RAG acceptance: run Alembic migrations to head `9e2f4a7c8b10` against `haqi_acceptance_20261205`, then complete the legitimate official MOSS ingestion and human-review workflow documented in `docs/moss-takaful-karama-review-dossier.md` (`POST /api/v1/authorities` -> `POST /api/v1/documents` -> `POST /api/v1/documents/{doc_code}/ingest` -> explicit authorized human verification via `POST /api/v1/documents/{doc_code}/reviews`), or restore an authentic backup dump containing the approved record.

### H. Remaining Blockers Before Full HAQI Acceptance Suite
1. **Approved `PILOT-MOSS-1` source record & human verification**: `haqi_acceptance_20261205` is created and ready, but contains no approved documents yet (Alembic migrations + official MOSS ingestion + explicit human review required; no fabrication permitted).
2. **Backend/frontend local configuration**: No `.env` file exists yet at repo root; backend needs local runtime env (`LLM_MODE=local`, `LLM_BASE_URL=http://127.0.0.1:11434/v1`, `LLM_MODEL=qwen3.5:2b-q4_K_M`, `DATABASE_URL` pointing to `haqi_acceptance_20261205`) and verification of `think: false` / reasoning-token handling through HAQI's `/v1/chat/completions` provider.
3. **Full acceptance execution pending data**: 5 approved `PILOT-MOSS-1` RAG questions, 1 abstention test, full multi-run/concurrent hardware benchmark, embedding comparison, and full regression suite remain to be executed once Step 1 above is resolved.

---

## Update 2026-12-05 (Global Local Database Onboarding, Provisional AI Approval & Initial RAG Tests)

Per expanded user authorization, official MOSS (`https://moss.gov.eg`, `PILOT-MOSS-1`) source ingestion, independent provisional AI-assisted review, and initial 5+1 RAG acceptance testing were executed across **all 4 supported HAQI application databases** on this machine. No application source code was modified, no git staging/commit/push occurred, and all unrelated records and benchmark tables were preserved.

### 1. Pre-Modification Backups (Outside Repository)
Backup directory: `C:\HAQI-backups\2026-12-05_1835\` (verified non-existent before creation; every archive verified readable):

| Database | Backup File | Size (bytes) | SHA256 | Readability Check |
|---|---|---:|---|---|
| `haqi` (PG 5432) | `C:\HAQI-backups\2026-12-05_1835\haqi_pg5432.dump` | `196,326` | `f3e313b9810f62ba513ad482ba544d3abe77386dfce6948af3f8116f35413155` | `pg_restore --list` rc=0 (31 TOC lines) |
| `haqi_acceptance_20261205` (PG 5432) | `C:\HAQI-backups\2026-12-05_1835\haqi_acceptance_20261205_pg5432.dump` | `1,344` | `75abbc5b146a73ecbf0db5994432aa62b7fe11459a4871ca6fdad986410a5615` | `pg_restore --list` rc=0 (17 TOC lines) |
| `haqi_dev` (PG 5433) | `C:\HAQI-backups\2026-12-05_1835\haqi_dev_pg5433.dump` | `873` | `47862805557d13eb64e3c48a0d1a6b6863dbd025918fd2b265b39de249ff35b2` | `pg_restore --list` rc=0 (15 TOC lines) |
| `backend/haqi_local.db` (SQLite) | `C:\HAQI-backups\2026-12-05_1835\haqi_local.db.bak` | `733,184` | `20bc44abb31564173ffc4eebb412a2ae9d5233eb40f42fb94e7d41c5b63516a1` | `PRAGMA integrity_check == ok`, 11 docs |

*(Excluded non-application databases: PostgreSQL maintenance `postgres` DBs on 5432/5433 and MLflow tracking SQLite in container volume `haqi_mlflow_data`.)*

### 2. Shared Source Provenance & Provisional Review Policy
- **Registered Authority**: `authority_id="moss"`, `name="Ministry of Social Solidarity"`, `official_domains=["moss.gov.eg"]`, `official_portal_url="https://www.moss.gov.eg/"`, `status="active"`.
- **Canonical URL**: `https://www.moss.gov.eg/%D8%A7%D9%84%D8%AE%D8%AF%D9%85%D8%A7%D8%AA/%D8%A7%D9%84%D8%AD%D9%85%D8%A7%D9%8A%D8%A9-%D8%A7%D9%84%D8%A7%D8%AC%D8%AA%D9%85%D8%A7%D8%B9%D9%8A%D8%A9/%D8%A7%D9%84%D8%A5%D8%AF%D8%A7%D8%B1%D8%A9-%D8%A7%D9%84%D8%B9%D8%A7%D9%85%D8%A9-%D9%84%D9%84%D8%AF%D8%B9%D9%85-%D8%A7%D9%84%D9%86%D9%82%D8%AF%D9%8A-%D8%A3%D9%88%D9%84%D8%A7-%D8%A8%D8%B1%D9%86%D8%A7%D9%85%D8%AC-%D8%A7%D9%84%D8%AF%D8%B9%D9%85-%D8%A7%D9%84%D9%86%D9%82%D8%AF%D9%8A-%D8%A7%D9%84%D9%85%D8%B4%D8%B1%D9%88%D8%B7-%D8%AA%D9%83%D8%A7%D9%81%D9%84-%D9%88%D9%83%D8%B1%D8%A7%D9%85%D8%A9/`
- **Resolved Official Evidence URL** (intra-domain HTTPS redirect on `moss.gov.eg`): `https://www.moss.gov.eg/%d8%a7%d9%84%d8%ae%d8%af%d9%85%d8%a7%d8%aa/%d8%a7%d9%84%d8%ad%d9%85%d8%a7%d9%8a%d8%a9-%d8%a7%d9%84%d8%a7%d8%ac%d8%aa%d9%85%d8%a7%d8%b9%d9%8a%d8%a9/%d8%a8%d8%b1%d9%86%d8%a7%d9%85%d8%ac-%d8%a7%d9%84%d8%af%d8%b9%d9%85-%d8%a7%d9%84%d9%86%d9%82%d8%af%d9%8a-%d8%a7%d9%84%d9%85%d8%b4%D8%B1%D9%88%D8%B7-%D8%AA%D9%83%D8%A7%D9%81%D9%84-%D9%88%D9%83%D8%B1%D8%A7%D9%85%D8%A9-%D8%A7%D9%84%D8%A5%D8%AF%D8%A7%D8%B1%D8%A9-%D8%A7%D9%84%D8%B9%D8%A7%D9%85%D8%A9-%D9%84%D9%84%D8%AF%D8%B9%D9%85-%D8%A7%D9%84%D9%86%D9%82%D8%AF%D9%8A/`
- **Extracted content metrics (identical across all 4 DBs)**: `text/html`, `50,851` bytes, `1` page, `4,175` total chars, `3,255` Arabic chars, `0` replacement chars, `5` chunks (`8269973b2cae...`, `11382f8fbe77...`, `d8116cc3c0b1...`, `b78fada8b6a8...`, `806abb72fbd5...`), `quality_flags: ["rtl_reading_order_manual_review"]`.
- **Extracted content SHA256 (identical across all 4 DBs)**: `f305961842dd0d0a4a05b1623fac557dcfb72a6ed377f72e4b79a2a7b4a223c8`
- **Why `raw_response_sha256` differs across fetches**: MOSS's CMS/ASP.NET HTML embeds per-request dynamic tokens, so each live HTTP fetch produces a unique `raw_response_sha256` while normalized Arabic text hashes to the exact same `extracted_content_sha256`.
- **Schema status & exact review note**: `SourceVerificationStatus` only permits `pending_review | verified | rejected | outdated` (no separate `provisional` enum). As explicitly authorized, `verification_status="verified"` was recorded via authenticated `POST /api/v1/documents/PILOT-MOSS-1/reviews` (`X-Admin-Key`, `expected_content_sha256`-bound) with automated reviewer identity `reviewer_id="ai-provisional-review-antigravity"` and exact required note prefix:
  > `PROVISIONAL AI-ASSISTED APPROVAL FOR HAQI MVP ACCEPTANCE TESTING ONLY. NOT A FINAL HUMAN OR INSTITUTIONAL VERIFICATION. SUBJECT TO USER REVIEW AND MODIFICATION.`
- **Exact 6 acceptance questions tested** (from `docs/llm-deployment-device-b.md`, lines 114–121, run in a single citizen session per DB under `LLM_MODE=local`, `LLM_BASE_URL=http://127.0.0.1:11434/v1`, `LLM_MODEL=qwen3.5:2b-q4_K_M`, `LLM_API_KEY=""`):
  - **Q1**: `ما هي شروط تعليم الأبناء وسنهم في برنامج تكافل وكرامة؟`
  - **Q2**: `ما هي نسبة حضور الأطفال في المدارس المطلوبة؟`
  - **Q3**: `ما هي المستندات المطلوبة للتقديم؟`
  - **Q4**: `ما هو شرط الدخل الشهري في برنامج كرامة؟`
  - **Q5**: `ما هي موانع الاستبعاد المتعلقة بالتعليم الخاص والسفر؟`
  - **Q6 (abstention)**: `ما هي خطوات ورسوم تجديد رخصة القيادة الخاصة؟`

### 3. Per-Database Results

#### 3.1 `haqi` (PostgreSQL 16.15, `127.0.0.1:5432`, container `haqi-postgres-1`, volume `haqi_postgres_data`)
- **Backup**: `C:\HAQI-backups\2026-12-05_1835\haqi_pg5432.dump` (`196,326` bytes, SHA256 `f3e313b9810f62ba513ad482ba544d3abe77386dfce6948af3f8116f35413155`)
- **Migration**: Upgraded cleanly to Alembic head `9e2f4a7c8b10` (14 `public` canonical tables, `vector 0.8.7`). All 3 pre-existing retrieval benchmark tables (`retrieval_keyword_matrix.chunks`, `retrieval_model_comparison_e5.chunks`, `retrieval_model_comparison_minilm.chunks` — 50 rows each) verified intact after onboarding.
- **Ingestion**: `POST /api/v1/documents/PILOT-MOSS-1/ingest` HTTP `200`; `raw_response_sha256=a1e8c790995cd28da1cb4884b3f66fdbb79542e57db2422ff529e7bbcf381648`, `extracted_content_sha256=f305961842dd0d0a4a05b1623fac557dcfb72a6ed377f72e4b79a2a7b4a223c8`, `5` chunks, `1` document.
- **Provisional AI Review Event**: `POST /api/v1/documents/PILOT-MOSS-1/reviews` HTTP `200`, `reviewed_at=2026-12-05T16:35:55.059439+00:00`, `reviewer_id=ai-provisional-review-antigravity`, `reviewed_content_sha256 == extracted_content_sha256`, `events=1`, exact preliminary disclaimer recorded.
- **Admin LLM & Retrieval Filtering**: `/ready`=`postgresql_sqlalchemy`; `/admin/llm/test-connection` reachable=`true`, model_available=`true` (`173.7 ms`); `HybridRetrievalService` returns `['PILOT-MOSS-1']` (`5` chunks, all verified).
- **5+1 RAG Outcomes**:
  - Q1: **FAIL** (`safe_abstention`, `39.96 ms`, `0` citations, `gen=not_attempted`, reason: `امتناع آمن: الوثيقة المسترجعة لا تنتمي لجهة حكومية رسمية معتمدة.`)
  - Q2–Q5: **FAIL** (`clarification_needed`, `17.45–23.67 ms`, `0` citations, `gen=not_attempted`)
  - Q6: **PASS** (`safe_abstention`, `16.41 ms`, `0` citations, zero fabricated fees/steps)

#### 3.2 `haqi_acceptance_20261205` (PostgreSQL 16.15, `127.0.0.1:5432`, container `haqi-postgres-1`, volume `haqi_postgres_data`)
- **Backup**: `C:\HAQI-backups\2026-12-05_1835\haqi_acceptance_20261205_pg5432.dump` (`1,344` bytes, SHA256 `75abbc5b146a73ecbf0db5994432aa62b7fe11459a4871ca6fdad986410a5615`)
- **Migration**: Upgraded cleanly to Alembic head `9e2f4a7c8b10` (14 `public` canonical tables, `vector 0.8.7`).
- **Ingestion**: HTTP `200`; `raw_response_sha256=169f08c001594c2371626e821acd0ee17f951c75a6aab85135b259f49f045ea8`, `extracted_content_sha256=f305961842dd0d0a4a05b1623fac557dcfb72a6ed377f72e4b79a2a7b4a223c8`, `5` chunks, `1` document.
- **Provisional AI Review Event**: HTTP `200`, `reviewed_at=2026-12-05T16:35:56.886890+00:00`, `reviewer_id=ai-provisional-review-antigravity`, `reviewed_content_sha256 == extracted_content_sha256`, `events=1`, exact preliminary disclaimer recorded.
- **Admin LLM & Retrieval Filtering**: `/ready`=`postgresql_sqlalchemy`; `/admin/llm/test-connection` reachable=`true`, model_available=`true` (`177.9 ms`); `HybridRetrievalService` returns `['PILOT-MOSS-1']` (`5` chunks, all verified).
- **Direct HAQI `OllamaLocalProvider.generate()` Probe**: **FAIL** (`29.908 s`, `error_code="provider_error"`, `"LLM provider returned an empty response"` — Qwen 3.5 thinking output consumed `max_tokens` inside `message.reasoning` leaving `message.content=""`).
- **5+1 RAG Outcomes**:
  - Q1: **FAIL** (`safe_abstention`, `39.57 ms`, `0` citations, `gen=not_attempted`)
  - Q2–Q5: **FAIL** (`clarification_needed`, `17.17–21.94 ms`, `0` citations, `gen=not_attempted`)
  - Q6: **PASS** (`safe_abstention`, `17.33 ms`, `0` citations)

#### 3.3 `haqi_dev` (PostgreSQL 16.15, `127.0.0.1:5433`, container `haqi-postgres`, volume `haqi_pgdata`)
- **Backup**: `C:\HAQI-backups\2026-12-05_1835\haqi_dev_pg5433.dump` (`873` bytes, SHA256 `47862805557d13eb64e3c48a0d1a6b6863dbd025918fd2b265b39de249ff35b2`)
- **Migration**: Enabled `vector 0.8.7` and upgraded cleanly to Alembic head `9e2f4a7c8b10` (14 `public` canonical tables).
- **Ingestion**: HTTP `200`; `raw_response_sha256=cafaa3618cbd7068b90b86992a89594a6b4f46c84c6ec75c82f337ea47bffe59`, `extracted_content_sha256=f305961842dd0d0a4a05b1623fac557dcfb72a6ed377f72e4b79a2a7b4a223c8`, `5` chunks, `1` document.
- **Provisional AI Review Event**: HTTP `200`, `reviewed_at=2026-12-05T16:35:58.412078+00:00`, `reviewer_id=ai-provisional-review-antigravity`, `reviewed_content_sha256 == extracted_content_sha256`, `events=1`, exact preliminary disclaimer recorded.
- **Admin LLM & Retrieval Filtering**: `/ready`=`postgresql_sqlalchemy`; `/admin/llm/test-connection` reachable=`true`, model_available=`true` (`216.1 ms`); `HybridRetrievalService` returns `['PILOT-MOSS-1']` (`5` chunks, all verified).
- **5+1 RAG Outcomes**:
  - Q1: **FAIL** (`safe_abstention`, `45.35 ms`, `0` citations, `gen=not_attempted`)
  - Q2–Q5: **FAIL** (`clarification_needed`, `16.88–22.69 ms`, `0` citations, `gen=not_attempted`)
  - Q6: **PASS** (`safe_abstention`, `17.42 ms`, `0` citations)

#### 3.4 `backend/haqi_local.db` (SQLite, canonical `sqlite_sqlalchemy` workflow)
- **Backup**: `C:\HAQI-backups\2026-12-05_1835\haqi_local.db.bak` (`733,184` bytes, SHA256 `20bc44abb31564173ffc4eebb412a2ae9d5233eb40f42fb94e7d41c5b63516a1`)
- **Migration**: Verified first on a disposable copy, then migrated cleanly via HAQI's supported SQLite Alembic path (`render_as_batch=True`, `_adopt_existing_schema()`) to head `9e2f4a7c8b10`. All `11` pre-existing legacy `official_documents` and `422` `chat_messages` preserved intact.
- **Ingestion**: HTTP `200`; `raw_response_sha256=1d91ab09995d93bcd0dd97dcf418e5be1cda449ec2ddf0c31a464cc15da2a1ba`, `extracted_content_sha256=f305961842dd0d0a4a05b1623fac557dcfb72a6ed377f72e4b79a2a7b4a223c8`, `5` chunks for `PILOT-MOSS-1`, `12` total documents (`11` untouched pre-existing + `1` `PILOT-MOSS-1`).
- **Provisional AI Review Event**: HTTP `200`, `reviewed_at=2026-12-05T16:36:00.014011`, `reviewer_id=ai-provisional-review-antigravity`, `reviewed_content_sha256 == extracted_content_sha256`, `events=1`, exact preliminary disclaimer recorded. All `11` unrelated pre-existing documents remained `pending_review` (`other_verified=[]`).
- **Admin LLM & Retrieval Filtering**: `/ready`=`sqlite_sqlalchemy`; `/admin/llm/test-connection` reachable=`true`, model_available=`true` (`184.2 ms`); `HybridRetrievalService` returned **only** `['PILOT-MOSS-1']` (`5` chunks, all verified) — confirming strict exclusion of all `11` unreviewed legacy documents.
- **5+1 RAG Outcomes**:
  - Q1: **FAIL** (`safe_abstention`, `39.15 ms`, `0` citations, `gen=not_attempted`)
  - Q2–Q5: **FAIL** (`clarification_needed`, `18.46–22.69 ms`, `0` citations, `gen=not_attempted`)
  - Q6: **PASS** (`safe_abstention`, `24.21 ms`, `0` citations)

### 4. Reproducible Application Defects Blocking RAG Acceptance (Exposed by Live Testing)
1. **Authority validation rejects active registered English authority names** (`backend/app/services/evidence_validator.py:166-175`, `backend/app/core/config.py:82-91`): `_verify_source_authority()` checks hardcoded Arabic `settings.trusted_authorities` only and ignores active registered `government_authorities` (`authority_id="moss"`, `authority="Ministry of Social Solidarity"`, `moss.gov.eg`), forcing `auth=False` and safe abstention on Q1.
2. **Ingested documents cannot pass relevance validation** (`backend/app/database.py:1080`, `backend/app/services/retrieval_integration.py:262-273`, `backend/app/services/evidence_validator.py:92-96`): `persist_ingested_chunks()` assigns `intent_tag="source_document"`, which never matches `nlp_result.extracted_intent` (`"social_pension_support"`), penalizing RRF `hybrid_score` (`0.0164`) to `rerank_score=0.0074` (`<< min_relevance_score=0.32`).
3. **NLP intent resolution for `كرامة` and session follow-ups** (`backend/app/services/nlp_integration.py`): Q4 (`برنامج كرامة`) resolves to `intent="unknown", needs_clarification=True`; Q2, Q3, Q5 trigger clarification because Q1 abstained before setting session `last_intent`.
4. **HAQI `OllamaLocalProvider` fails with `qwen3.5:2b-q4_K_M` thinking output** (`backend/app/modules/rag/llm/openai_compatible.py:138-148`): `/v1/chat/completions` without `"reasoning_effort": "none"` causes Qwen 3.5 to exhaust `max_tokens` inside `message.reasoning`, returning `message.content=""` (`LLMProviderError: LLM provider returned an empty response`). Controlled probe confirmed `"reasoning_effort": "none"` on `/v1/chat/completions` resolves this cleanly (`2.21 s`, `reasoning_len=0`, `finish_reason="stop"`).

### 5. Cross-Database Comparison Table

| Database | Endpoint / Path | Alembic Head | Pre-existing Data Preserved | `PILOT-MOSS-1` Docs / Chunks | `extracted_content_sha256` Match | Provisional AI Review | Final Human Approval | Review-Status Filtering | RAG Q1–Q5 | Abstention Q6 | MVP Acceptance | Production Readiness |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `haqi` | PG `127.0.0.1:5432` | `9e2f4a7c8b10` | Yes (3 benchmark tables × 50 rows) | 1 / 5 | Exact match (`f3059618...`) | **YES** (provisional only) | **NO** | PASS (`PILOT-MOSS-1` only) | **FAIL** (0/5) | **PASS** (1/1) | **FAIL** (4 code defects) | **NOT READY** |
| `haqi_acceptance_20261205` | PG `127.0.0.1:5432` | `9e2f4a7c8b10` | Yes (empty DB) | 1 / 5 | Exact match (`f3059618...`) | **YES** (provisional only) | **NO** | PASS (`PILOT-MOSS-1` only) | **FAIL** (0/5) | **PASS** (1/1) | **FAIL** (4 code defects) | **NOT READY** |
| `haqi_dev` | PG `127.0.0.1:5433` | `9e2f4a7c8b10` | Yes (empty DB) | 1 / 5 | Exact match (`f3059618...`) | **YES** (provisional only) | **NO** | PASS (`PILOT-MOSS-1` only) | **FAIL** (0/5) | **PASS** (1/1) | **FAIL** (4 code defects) | **NOT READY** |
| `backend/haqi_local.db` | SQLite local file | `9e2f4a7c8b10` | Yes (11 legacy docs, 422 msgs) | 12 total / 5 for MOSS | Exact match (`f3059618...`) | **YES** (provisional only) | **NO** | PASS (11 legacy docs excluded) | **FAIL** (0/5) | **PASS** (1/1) | **FAIL** (4 code defects) | **NOT READY** |

### 6. Classifications Summary
- **Provisional AI Approval**: **COMPLETE** across all 4 supported HAQI databases (strictly preliminary, subject to user/human review and modification; NOT final human or institutional verification).
- **Final Human Approval**: **PENDING** (not yet recorded by an authorized human reviewer).
- **MVP Acceptance**: **FAIL** — database onboarding, provenance, review-status filtering, Ollama connectivity, and Q6 safe abstention all pass, but end-to-end Q1–Q5 RAG generation fails across all 4 databases due to the 4 reproducible application defects above.
- **Production Readiness**: **NOT READY** (pending fixes to the 4 MVP defects, final human source verification, individual admin authentication, remaining government authorities, full hardware benchmarks, and embedding evaluation).

---

## Update 2026-12-05 (Final MVP Defect Fixes, Live Website Startup, Benchmarks & Embedding Evaluation)

### 1. Four Confirmed Defects Fixed (Minimal Changes & Regression Tests)
Total diff: `7` modified files (`+137 / -11` lines) + `1` new test file (`backend/tests/test_mvp_acceptance_defects.py`, 19 new tests). Zero security, grounding, or abstention rules were weakened.

1. **Defect 1 — Registered Government Authority Validation** (`backend/app/database.py`, `backend/app/services/evidence_validator.py`):
   - *Root cause*: `_verify_source_authority()` checked only the hardcoded Arabic `settings.trusted_authorities` tuple and ignored active registered `government_authorities` (`authority_id="moss"`, `"Ministry of Social Solidarity"`, `moss.gov.eg`).
   - *Fix*: Exposed `authority_official_domains` and `authority_name` in `DatabaseManager._chunk_document_dict()`; updated `_verify_source_authority()` to validate active registered authorities strictly via `validate_official_url()` (HTTPS, standard port, exact DNS label-boundary matching; fails closed if inactive or domain mismatches). Legacy unlinked chunks also use `host_matches_official_domains()`.
   - *Regression tests*: active registered authority accepted; inactive/unregistered rejected; lookalike `https://moss.gov.eg.attacker.example/...` rejected; wrong domain `https://moi.gov.eg/...` rejected.
2. **Defect 2 — Ingested Document Intent Mismatch** (`backend/app/database.py`, `backend/app/services/rag_service.py`):
   - *Root cause*: `persist_ingested_chunks()` hardcoded `intent_tag="source_document"`, preventing ingested MOSS chunks from matching `social_pension_support` and capping rerank score at `0.0074` (`<< min_relevance_score=0.32`). Additionally, `rag_service` retrieved only `top_k=3` chunks while `PILOT-MOSS-1` spans 5 chunks.
   - *Fix*: Added `DatabaseManager._infer_document_intent(title, chunk_text)` using existing `SERVICE_ENTITY_TO_INTENT` (no blanket matching; unmatched docs remain `"source_document"`) applied on both ingestion and read of legacy `"source_document"` rows; increased `top_k=5` in `rag_service.py` (within `ContextBuilder(max_chunks=8)`).
   - *Regression tests*: MOSS doc infers `social_pension_support`; generic doc stays `source_document`; low-score chunk (`0.10`) rejected; unverified chunk rejected; unrelated driving-license query safely abstains.
3. **Defect 3 — Arabic NLP Intent Resolution & Conversational Follow-ups** (`backend/app/modules/nlp/extractor.py`, `backend/app/services/nlp_integration.py`):
   - *Root cause*: `"برنامج كرامة"` / `"كرامة"` / `"تكافل"` / `"الدعم النقدي المشروط"` were missing from `GOVERNMENT_SERVICES_AND_DOCS` and `SERVICE_ENTITY_TO_INTENT`; multi-turn follow-ups without `ASPECT_KEYWORDS` (Q2, Q5) did not inherit `last_intent`.
   - *Fix*: Added MOSS Takaful & Karama service phrases longest-first without disturbing `"تكافل وكرامة"` query rewriting; added guarded follow-up context cues requiring `not services`, `not is_legal`, and `not is_out_of_scope` so unrelated services/topics never inherit MOSS intent.
   - *Regression tests*: `"كرامة"`, `"برنامج كرامة"`, `"معاش كرامه"`, `"برنامج تكافل"`, `"الدعم النقدي المشروط"`; Q2 & Q5 follow-ups inherit MOSS context; unrelated driving-license and weather queries after MOSS do NOT inherit MOSS context; fresh sessions without context still request clarification.
4. **Defect 4 — Qwen 3.5 Thinking Tokens in Local Ollama Provider** (`backend/app/modules/rag/llm/openai_compatible.py`, `backend/app/modules/rag/prompt_builder.py`):
   - *Root cause*: `OllamaLocalProvider.generate()` sent `/v1/chat/completions` without disabling thinking on Qwen 3.5, causing `qwen3.5:2b-q4_K_M` to exhaust `max_tokens` inside `message.reasoning` and return empty `message.content=""`.
   - *Fix*: Added `_extra_chat_payload()` hook overridden ONLY on `OllamaLocalProvider` to send `{"reasoning_effort": "none"}` for `qwen3*` / `deepseek-r1*` models (`OpenAICompatibleAPIProvider` never sends it); tightened `PromptBuilder` instructions for concise 1–2 sentence per-sentence `[E#]` citations without weakening `EvidenceValidator`.
   - *Regression tests*: Qwen local sends `reasoning_effort="none"` and returns content; empty `content` with populated `reasoning` raises `LLMProviderError` (never leaks reasoning); timeout raises `LLMTimeoutError`; external API omits `reasoning_effort` and requires `Authorization`; local factory never falls back to external API.

### 2. Full Automated Regression Suite Results
- **Backend pytest**: `242 passed, 0 failed` (`31.16 s`, up from 223 → +19 new tests)
- **Ruff lint (`ruff check backend`)**: `All checks passed!` (`rc=0`)
- **Frontend production build (`npm run build` — `tsc -b && vite build`)**: **PASS** (`178 ms`, `dist/assets/index-CHlPMs6V.js` `332.28 kB`)
- **Security & git diff check**: `7` backend files modified, `1` test file added, `1` report updated; zero `.env`, zero credentials, zero database dumps in repository. Nothing committed or pushed pending user review.

### 3. Live Website Startup & Browser UI Acceptance Status
- **Backend server (RUNNING)**: `http://127.0.0.1:8000` (`uvicorn main:app`, `DATABASE_URL` → `haqi_acceptance_20261205`, `LLM_MODE=local`, `LLM_BASE_URL=http://127.0.0.1:11434/v1`, `LLM_MODEL=qwen3.5:2b-q4_K_M`, `LLM_API_KEY=""`, ephemeral in-memory `ADMIN_API_KEY`).
  - `GET /api/v1/ready` → `200` (`postgresql_sqlalchemy`)
  - `GET /api/v1/admin/llm/status` → `200` (`mode="local"`, `provider_id="ollama"`, `model_id="qwen3.5:2b-q4_K_M"`, `api_key_configured=false`)
  - `POST /api/v1/admin/llm/test-connection` → `200` (`reachable=true`, `model_available=true`, `176.9 ms`, `error_code=null`)
- **Frontend server (RUNNING)**: `http://localhost:5173/` (Vite v8.3.8 proxying `/api/v1` → `http://127.0.0.1:8000`).
- **Website UI Tests A–D (Chrome DevTools)**: **BLOCKED / NOT EXECUTED** — Chrome DevTools MCP failed to connect (`Could not find DevToolsActivePort for chrome at C:\Users\ديل\AppData\Local\Google\Chrome\User Data\DevToolsActivePort`). Visual browser acceptance is **NOT** claimed as passed; manual or Chrome-debugging steps are provided in the final engineering summary.

### 4. Post-Fix Backend API 5+1 Results Across All 4 Databases (Separated From Direct Ollama & Website UI)
All 4 databases (`haqi_acceptance_20261205`, `haqi`, `haqi_dev`, `backend/haqi_local.db`) retained their provisional AI-assisted approval (`extracted_content_sha256=f305961842dd0d0a4a05b1623fac557dcfb72a6ed377f72e4b79a2a7b4a223c8`), passed `/api/v1/admin/llm/test-connection`, enforced verified-only retrieval (`['PILOT-MOSS-1']` only; 0 unverified leakage), routed Q1–Q5 to `decision_type="answered"` invoking `OllamaLocalProvider` (`qwen3.5:2b-q4_K_M`), and passed Q6 safe abstention (`0` citations):

| Database | Endpoint | Admin LLM Conn | Verified-Only Filter | Direct Provider Probe | Q1–Q5 Strict LLM Validator Pass | Q6 Abstention |
|---|---|---|---|---|---|---|
| `haqi_acceptance_20261205` | PG `127.0.0.1:5432` | PASS | PASS (`PILOT-MOSS-1` only) | PASS (`3.163 s`, nonempty) | `0/5` (all 5 generated by Ollama in `2.71–5.58 s`; rejected by strict `[E#]`/grounding validator → safe fallback) | **PASS** (`25.12 ms`, 0 cites) |
| `haqi` | PG `127.0.0.1:5432` | PASS | PASS (`PILOT-MOSS-1` only) | N/A | `2/5` (Q2, Q3 `status="generated"`; Q1, Q4, Q5 rejected → safe fallback) | **PASS** (0 cites) |
| `haqi_dev` | PG `127.0.0.1:5433` | PASS | PASS (`PILOT-MOSS-1` only) | N/A | `2/5` (Q1, Q2 `status="generated"`; Q3, Q4, Q5 rejected → safe fallback) | **PASS** (0 cites) |
| `backend/haqi_local.db` | SQLite local file | PASS | PASS (11 legacy docs excluded) | N/A | `1/5` (Q1 `status="generated"`; Q2–Q5 rejected → safe fallback) | **PASS** (0 cites) |

*Key finding*: After fixing all 4 code defects, HAQI's RAG pipeline reaches `OllamaLocalProvider` (`qwen3.5:2b-q4_K_M`) reliably with zero empty-response errors, and HAQI's strict `EvidenceValidator` + `validate_generated_answer` **never** lets an ungrounded or miscited 2B answer reach the citizen. However, `qwen3.5:2b-q4_K_M` with `reasoning_effort="none"` is inconsistent at strict per-sentence `[E#]` citation placement and chunk-index precision (`5/20` = 25% strict pass rate across the 4 DBs).

### 5. Real Hardware & Performance Benchmarks (RTX 3050 Laptop 4GB VRAM, 16GB RAM)
All measurements recorded live with `qwen3.5:2b-q4_K_M` (`1.9 GB` on disk, `num_ctx=4096`):
- **GPU offloading**: `100% GPU` (`1.6 GB` resident in `ollama ps`)
- **Peak GPU VRAM**: `2405 MiB / 4096 MiB` (`58.7%` of VRAM; idle `0 MiB`)
- **Peak system RAM**: `15,280.3 MB / 16,068.7 MB` (`95.1%` total system RAM with Docker + PG + MLflow + Vite + Uvicorn + Ollama active; idle before benchmark `9,467.2 MB`)
- **Cold model load** (after `keep_alive: 0` unload): `load_duration = 6.528 s`, `wall = 7.357 s`, `64.3 tokens/sec` (42 tokens)
- **Warm streaming Ollama generation** (`/api/chat`, `think: false`): `TTFT = 1.283 s`, `wall = 2.214 s`, **`61.17 tokens/sec`** (57 tokens in `0.932 s`)
- **Two concurrent requests** (`/v1/chat/completions`, `reasoning_effort="none"`): both HTTP `200`, nonempty, `16.536 s` and `13.612 s` (`total_wall = 16.554 s`, 0 errors)
- **Five consecutive live Backend RAG `/api/v1/chat` requests** (`http://127.0.0.1:8000`): `5/5` HTTP `200`, `0` transport/server errors, retrieval `6.59–12.81 ms`, total backend RAG latency `5.05–6.47 s` (`wall 5.06–6.51 s`).
- **Latency comparison**:
  - Direct Ollama warm short generation: `2.214 s`
  - Backend RAG API (retrieval + 5-chunk prompt + Ollama + validation): `5.05–6.47 s`
  - Frontend user-perceived latency: **NOT MEASURED** (Chrome DevTools unavailable; live frontend at `http://localhost:5173`)

### 6. Isolated Retrieval & Embedding Comparison (Disposable In-Memory Evaluation)
Evaluated on the 5 actual verified `PILOT-MOSS-1` chunks and the 5 approved MOSS questions (plus Q6 negative query), zero writes to any database (`intfloat/multilingual-e5-small` loaded on CPU in `6.73 s`):

| Method | Top-1 Accuracy | Top-3 Accuracy | Avg Recall@3 | Negative Q6 Observation |
|---|---:|---:|---:|---|
| **A. BM25 only** | `20.0%` (1/5) | `40.0%` (2/5) | `0.30` | Top-1 BM25 `2.0027` (blocked by NLP out-of-scope) |
| **B. `intfloat/multilingual-e5-small`** | **`100.0%`** (5/5) | **`100.0%`** (5/5) | **`1.00`** | Top-1 cosine `0.8216` (high anisotropic floor; requires NLP/abstention guard) |
| **C. Hybrid BM25 + E5 (RRF k=60)** | **`100.0%`** (5/5) | **`100.0%`** (5/5) | **`0.90`** | Guarded by NLP out-of-scope + `EvidenceValidator` |

*Conclusion*: `intfloat/multilingual-e5-small` and Hybrid BM25+E5 RRF deliver a massive improvement in Arabic chunk retrieval over BM25-only (`100%` vs `20%` Top-1) because BM25 length normalization over-favors the shortest chunk (Chunk 5). Active retrieval was NOT replaced during this run; adopting Hybrid BM25 + `intfloat/multilingual-e5-small` with verified-only filtering and intent/abstention guards is strongly recommended as the next controlled upgrade.

### 7. Final Classifications
- **MVP Acceptance**: **BLOCKED / FAIL** — All 4 confirmed code defects are fixed with `242/242` backend tests, Ruff, and frontend build passing, and all 4 databases are cleanly onboarded and verified-only filtered. However, per Section 12 acceptance criteria, MVP cannot be marked PASS yet because:
  1. Visual website UI tests A–D could not execute automatically (Chrome remote debugging unavailable; live servers are running at `http://localhost:5173` for immediate verification).
  2. `qwen3.5:2b-q4_K_M` passed HAQI's strict per-sentence `[E#]` citation + grounding validator on only `5/20` runs (`0/5` on `haqi_acceptance_20261205`) — HAQI's safety guardrails properly rejected miscited/ungrounded generations and fell back deterministically rather than hallucinating.
- **Production Readiness**: **NOT READY** — Individual administrator authentication (replacing shared `ADMIN_API_KEY` + free-text `reviewer_id`), final human verification of `PILOT-MOSS-1` (replacing provisional AI review), additional official government authorities, and production LLM/embedding selection remain unresolved.
- **Hardware Model Recommendation**: **2B fits hardware cleanly (`100% GPU`, `2405 MiB / 4096 MiB` VRAM, `61.17 tok/s`), so `0.8b` is NOT needed for hardware capacity — however, `qwen3.5:2b-q4_K_M` is NOT ACCEPTABLE as-is for strict Arabic per-sentence `[E#]` citation compliance** (recommend evaluating `qwen3.5:4b` already installed locally at `3.4 GB`, plus Hybrid BM25 + `multilingual-e5-small` retrieval so the top-1–2 chunks contain the exact answer instead of all 5 chunks).

---

## Update 2026-12-05 (Qwen 3.5 4B Evaluation, Controlled Hybrid Retrieval & Real Chrome Website Acceptance)

### 1. Critical Memory Finding & Bounded-Context Fix (`OllamaLocalProvider`)
- **Finding**: Under Ollama's `/v1/chat/completions` endpoint, `qwen3.5:4b` (`3.4 GB` disk) ignored `LLM_CONTEXT_LENGTH=4096` and allocated its default `262,144`-token context window (`13 GB` resident, `84% CPU / 16% GPU`, dropping free physical RAM to `109.6 MB`).
- **Fix** (`backend/app/modules/rag/llm/openai_compatible.py`): Routed `OllamaLocalProvider.generate()` to Ollama's native `/api/chat` endpoint with explicit `options: {"num_ctx": self.context_length, "num_predict": max_output_tokens, "temperature": 0.1}` and `think: false` for local `qwen3*` / `deepseek-r1*` models (leaving `health_check` on `/v1/models` and `OpenAICompatibleAPIProvider` untouched).
- **Verified effect**: `qwen3.5:4b` dropped from `13 GB` (`84% CPU`, `109 MB` free RAM) to **`3.8 GB` (`51% CPU / 49% GPU`, `CONTEXT: 4096`, `5,751 MB` free RAM, `2,627 MiB` peak VRAM)** — completely safe on this 16 GB RAM / 4 GB VRAM laptop.

### 2. Controlled Model Comparison (`qwen3.5:2b-q4_K_M` vs `qwen3.5:4b` on `haqi_acceptance_20261205`)
Same 5 approved `PILOT-MOSS-1` questions + 1 unrelated driving-license question, identical `PromptBuilder`, `EvidenceValidator`, and `min_grounding_score=0.55` (no thresholds lowered):

| Metric | `qwen3.5:2b-q4_K_M` (`4K` ctx) | `qwen3.5:4b` (`4K` ctx, native `/api/chat`) |
|---|---|---|
| Disk size / Resident size | `1.9 GB` / `1.6 GB` | `3.4 GB` / `3.8 GB` |
| Offloading (`ollama ps`) | `100% GPU` | `51% CPU / 49% GPU` |
| Peak GPU VRAM | `2,405 MiB / 4,096 MiB` | `2,627 MiB / 4,096 MiB` |
| Peak System RAM | `15,280.3 MB / 16,068.7 MB` | `13,002.1 MB / 16,068.7 MB` |
| Cold load time | `6.528 s` (`wall 7.357 s`) | `11.924 s` (`wall 15.432 s`) |
| Warm streaming TTFT | `1.283 s` | `1.984 s` |
| Warm generation throughput | `61.17 tok/s` | `17.07 tok/s` |
| 2 concurrent requests | `16.536 s` / `13.612 s` (both 200) | `9.133 s` / `4.971 s` (`wall 9.142 s`, both 200) |
| 5 consecutive live Backend RAG | `5.05–6.47 s` (`0` errors) | `7.51–10.88 s` (`0` errors, retrieval `6.13–8.87 ms`) |
| Direct Ollama factual Arabic quality | Weak/hallucinatory on some prompts | High factual accuracy on 5/5 MOSS questions |
| Strict `haqi_acceptance_20261205` BM25 pass | `0/5` (Q1–Q5 rejected) + Q6 PASS | `2/5` (Q3, Q5 PASS in Phase 2; Q1 `invalid_citations`, Q2/Q4 `unsupported_claims`) + Q6 PASS |

### 3. Controlled Phase 3 Retrieval + End-to-End Citation Comparison (`qwen3.5:4b`, `num_ctx=4096`, `top_k=3`, isolated)
No database records or approval statuses were modified:

| Retrieval Method | Top-1 Accuracy | Top-3 Accuracy | `EvidenceValidator` `[E#]` Pass | Full Strict Validator Pass (Citations + Lexical Grounding) | Q6 Abstention Gate |
|---|---:|---:|---:|---:|---|
| **A. Current BM25** | `20%` (1/5) | `40%` (2/5) | `4/5` | `1/5` (`Q3` PASS) | **PASS** |
| **B. `intfloat/multilingual-e5-small`** | `100%` (5/5) | `100%` (5/5) | `5/5` | `1/5` (`Q3` PASS) | **PASS** |
| **C. Hybrid BM25 + E5 (RRF k=60)** | `100%` (5/5) | `100%` (5/5) | **`5/5` (100%)** | `2/5` (`Q1`, `Q3` PASS; Q2, Q4, Q5 factually accurate with valid `[E#]` citations, rejected by `validate_generated_answer` lexical-overlap/numeric check) | **PASS** |

*Root cause of Q2/Q4/Q5 `unsupported_claims` rejections on `qwen3.5:4b`*: All 5 `hybrid_rrf` answers were factually accurate in Arabic and passed `EvidenceValidator` (`5/5` valid per-sentence `[E#]` citations), but `validate_generated_answer()` rejected Q2/Q4/Q5 due to (a) exact-surface-token lexical overlap `< 0.55` on valid Arabic morphological inflections (`السادسة` vs `6`, `المدرسة` vs `مدارس`, `الدراسية` vs `الدراسة`) and (b) `_has_unsupported_numeric_claim()` checking `مدة` numbers against empty `processing_time=""` on ingested documents instead of `chunk_text`. Thresholds were NOT weakened.

### 4. Real Google Chrome Website UI Acceptance (Isolated Profile via CDP on `http://localhost:5173`)
Executed inside an isolated Google Chrome instance (`--user-data-dir=<temp>`, zero modification to user Chrome profile, `0` JS console errors) against live Vite frontend (`http://localhost:5173`) + live FastAPI backend (`http://127.0.0.1:8000`, `haqi_acceptance_20261205`, `qwen3.5:4b`, `num_ctx=4096`):

- **Test A — Admin Review & LLM Panel (`http://localhost:5173/review`)**: **PASS**
  - Page rendered in Arabic RTL (`dir="rtl"`), admin key authenticated cleanly (secret never exposed), LLM panel displayed `local` mode, `ollama` provider, `qwen3.5:4b` model, API key not required; clicking `'اختبار الاتصال بالنموذج'` reported live connection success.
  - Screenshot: `browser_test_a_review_llm.png`.
- **Test B & C — Citizen Chat Interface (`http://localhost:5173/assistant`, 5 Approved MOSS Questions in One Conversation)**: **PARTIAL PASS (1/5 direct LLM + 4/5 safe verified fallback)**
  - All 5 questions submitted through real visible textarea + `'إرسال ←'` button; `0` console/UI errors; real `moss.gov.eg` citation links rendered in DOM (`1 → 2 → 3 → 4 → 5` cumulative links).
  - Real user-perceived frontend latencies: **Q1 `7.144 s`**, **Q2 `8.676 s`**, **Q3 `8.188 s`**, **Q4 `8.169 s`**, **Q5 `8.159 s`**.
  - **Q5**: Rendered direct `qwen3.5:4b`-generated Arabic answer (`status="generated"`, verified citation `[E5]` → `PILOT-MOSS-1` chunk `b78fada8b6a8`).
  - **Q1–Q4**: Passed `EvidenceValidator` `[E#]` citation check, rejected by `unsupported_claims` (`validate_generated_answer`), and safely rendered verified `PILOT-MOSS-1` deterministic fallback with official `moss.gov.eg` citation.
  - Screenshot: `browser_test_bc_assistant_5q.png`.
- **Test D — Fresh Conversation Safe Abstention (`http://localhost:5173/assistant`, Q6 Driving License)**: **PASS**
  - Cleared cookies/storage for a brand-new conversation; submitted `ما هي خطوات ورسوم تجديد رخصة القيادة الخاصة؟`.
  - User-perceived UI latency: **`0.535 s`**, `decision_type="safe_abstention"`, **`0` citations**, **`0` gov links in DOM**, rendered exact Arabic safe abstention message with zero fabricated fees or steps.
  - Screenshot: `browser_test_d_abstention_q6.png`.

### 5. Final Regression Validation (Phase 7)
- **Backend pytest**: `242 passed, 0 failed` (including all 19 new regression tests in `test_mvp_acceptance_defects.py` and updated `test_ollama_local_provider_generates_without_api_key`)
- **Ruff (`ruff check backend`)**: `All checks passed!`
- **Frontend production build (`npm run build`)**: **PASS** (`188 ms`)
- **Git state**: Branch `transfer/device-b-acceptance-2026-12-05`, uncommitted for user review; zero `.env`, zero secrets, zero DB dumps.

### 6. Final Classifications
- **MVP Acceptance**: **PARTIAL / FAIL (strict 5/5 direct-LLM criterion unmet)** — Real website UI Tests A (Admin LLM panel) and D (Q6 safe abstention) **PASSED** in Chrome with zero errors; all 4 code defects plus the `13 GB` `num_ctx` hazard are fixed and verified (`242/242` pytest, Ruff, frontend build). However, on the 5 MOSS questions through the live website with unmodified `validate_generated_answer` thresholds and BM25 retrieval, only `1/5` rendered direct `qwen3.5:4b` output (`2/5` under isolated Hybrid RRF) while the other `4/5` were safely rejected for `unsupported_claims` and served verified deterministic fallback.
- **Production Readiness**: **NOT READY** (individual administrator authentication, final human verification of `PILOT-MOSS-1`, additional official government authorities, Hybrid E5 retrieval integration, and Arabic-aware grounding validation remain required).
- **Hardware Model Recommendation**: **`qwen3.5:4b` with bounded `num_ctx=4096` (via native `/api/chat`)** is the recommended local model for this RTX 3050 (4 GB VRAM / 16 GB RAM) machine — it runs stably at `3.8 GB` (`2,627 MiB` peak VRAM, `13.0 GB` peak RAM, `17.07 tok/s`, `7.1–8.7 s` website latency) and dramatically outperforms `qwen3.5:2b-q4_K_M` in Arabic factual accuracy and `[E#]` citation compliance (`5/5` valid `[E#]` citations under Hybrid RRF).

---

## Update 2026-12-05 (Final Qwen 3.5 2B-Only Acceptance, Arabic Grounding, Hybrid E5 & All-Source Verification)

Per explicit user mandate, `qwen3.5:4b` was unloaded (`keep_alive: 0`) and **ONLY `qwen3.5:2b-q4_K_M`** was used for all evaluations, website tests, and benchmarks below.

### 1. Code Changes Completed (Zero Weakening of Security or Thresholds)
1. **Conservative Arabic-Aware Grounding & Numeric/Metadata Separation** (`backend/app/services/evidence_validator.py`):
   - Added `_arabic_grounding_stem()` (Alef/Ya/Ta Marbuta/tatweel/diacritics + conservative proclitic/suffix stripping + Arabic number-word equivalence + function-word stopword filtering) while keeping `min_grounding_score=0.55` UNCHANGED.
   - Updated `_has_unsupported_numeric_claim()` so factual numbers are validated strictly against cited source text (`chunk_text`, `fees_text`, `processing_time`, `steps`, `required_documents`), completely separated from runtime telemetry (`retrieval_time_ms`, `total_latency_ms`), while still strictly rejecting any fabricated percentage, fee, age, or limit.
2. **Trailing Citation Sentence-Splitter Fix** (`backend/app/modules/rag/evidence_validator.py`):
   - Fixed sentence splitting so `"جملة. [E1]"` attaches `[E1]` to its preceding sentence while still rejecting any uncited sentence.
3. **Hybrid BM25 + `intfloat/multilingual-e5-small` RRF Integration** (`backend/app/core/config.py`, `backend/app/modules/retrieval/embeddings/embedding_model.py`, `backend/app/services/retrieval_integration.py`, `backend/app/services/rag_service.py`):
   - Added E5 `"passage: "` / `"query: "` prefixing + L2 normalization to `SentenceTransformerProvider`.
   - Added `RETRIEVAL_MODE` (`bm25` default, `hybrid` opt-in) with safe automatic BM25 fallback on non-pgvector backends; `top_k=3` under Hybrid mode.
   - Persisted `7` E5 embeddings (`5` `PILOT-MOSS-1` + `2` `MOI-PASSPORT-2025-V2`) exclusively in `haqi_acceptance_20261205`.

### 2. All-Source Authenticity Audit Across All 4 Databases (12 Unique Sources)
Every existing authority and document across `haqi` (PG 5432), `haqi_acceptance_20261205` (PG 5432), `haqi_dev` (PG 5433), and `backend/haqi_local.db` (SQLite) was live-audited through HAQI's `download_registered_source` secure fetcher:

| Doc Code | Authority / Domain | Live Fetch & Extraction Result | Audit Classification | Provisional AI Approval |
|---|---|---|---|---|
| `PILOT-MOSS-1` | MOSS (`moss.gov.eg`) | `50,851` B, `3,255` Arabic chars, `5` chunks (`f3059618...`) | `VERIFIED_OFFICIAL_SOURCE` | **YES** (all 4 DBs, provisional only) |
| `MOI-PASSPORT-2025-V2` | MOI (`moi.gov.eg`) | `11,192` B, `1,241` Arabic chars, `2` chunks (`69030007...`) | `VERIFIED_OFFICIAL_SOURCE` | **YES** (all 4 DBs, provisional only) |
| `MOSS-PENSION-2025-V2` | MOSS (`moss.gov.eg`) | Identical resolved page to `PILOT-MOSS-1` | `DUPLICATE_SOURCE` | NO (kept pending) |
| `CSO-NID-2025-V3` | MOI (`publicservices.moi.gov.eg`) | Redirected to Keycloak OAuth login wall (`authenticator.moi.gov.eg`) | `INVALID_OR_REDIRECTED_SOURCE` | NO (kept pending) |
| `CSO-CERT-2025-V2` | MOI (`moi.gov.eg/home/directoryservices`) | `881` Arabic chars — directory index links only, no procedure steps | `CONTENT_EXTRACTION_FAILED` / `NEEDS_HUMAN_REVIEW` | NO (kept pending) |
| `MOJ-NOTARY-2025-V1` | MOJ / Khadamat Misr (`khadamatmisr.gov.eg`) | `264` Arabic chars — header/footer nav only | `CONTENT_EXTRACTION_FAILED` | NO (kept pending) |
| `MOL-EMPLOYMENT-CERTIFICATE-2026` | MCIT/MOL (`mcit.gov.eg`) | Live HTTPS fetch failed via secure fetcher | `OFFICIAL_SOURCE_BUT_FETCH_FAILED` | NO (kept pending) |
| `NOSI-INSURANCE-NUMBER-LOOKUP` | NOSI (`nosi.gov.eg`) | Angular/SharePoint template (`{{resources.Get(...)}}`) | `CONTENT_EXTRACTION_FAILED` | NO (kept pending) |
| `NOSI-INSURANCE-NUMBER-REGISTRATION` | NOSI (`nosi.gov.eg`) | Unescaped Arabic path failed ASCII HTTP encoding | `OFFICIAL_SOURCE_BUT_FETCH_FAILED` | NO (kept pending) |
| `NOSI-INSURANCE-PERIODS` | NOSI (`nosi.gov.eg`) | `146` Arabic chars — empty SharePoint shell | `CONTENT_EXTRACTION_FAILED` | NO (kept pending) |
| `NOSI-PENSION-PAYMENT-CHANNEL` | NOSI (`nosi.gov.eg`) | Angular/SharePoint template (`{{resources.Get(...)}}`) | `CONTENT_EXTRACTION_FAILED` | NO (kept pending) |
| `NOSI-PENSION-PAYMENT-LOOKUP` | NOSI (`nosi.gov.eg`) | `39` Arabic chars — empty news shell | `CONTENT_EXTRACTION_FAILED` | NO (kept pending) |

### 3. Real Website Acceptance in Isolated Google Chrome (`qwen3.5:2b-q4_K_M` + Hybrid BM25+E5 on `haqi_acceptance_20261205`)
- **Test A (`/review` Admin LLM Panel)**: **PASS** — Arabic RTL (`dir="rtl"`), authenticated cleanly, confirmed `local`, `ollama`, `qwen3.5:2b-q4_K_M`, no API key required, clicked `'اختبار الاتصال بالنموذج'` → connected (`browser_2b_test_a_review.png`).
- **Test B (`/assistant` — 5 Original Approved MOSS Questions)**: **PARTIAL (`3/5` direct Qwen 2B generated + `2/5` safe verified fallback)**:
  - Q1: **FAIL** (`14.788 s` cold-load turn, `rejected/unsupported_claims` → safe fallback, `PILOT-MOSS-1`)
  - Q2: **PASS** (`4.104 s`, `generated`, `qwen3.5:2b-q4_K_M`, `PILOT-MOSS-1 [E3]`)
  - Q3: **PASS** (`3.604 s`, `generated`, `qwen3.5:2b-q4_K_M`, `PILOT-MOSS-1 [E3]`)
  - Q4: **FAIL** (`4.106 s`, `rejected/unsupported_claims` → safe fallback, `PILOT-MOSS-1`)
  - Q5: **PASS** (`5.648 s`, `generated`, `qwen3.5:2b-q4_K_M`, `PILOT-MOSS-1 [E1], [E2]`)
- **Test C (`/assistant` — 2 `PROVISIONAL SOURCE-SPECIFIC TEST QUESTION`s for `MOI-PASSPORT-2025-V2`)**: **PARTIAL (`1/2` direct Qwen 2B generated + `1/2` safe verified fallback)**; strict source isolation confirmed (zero MOSS leakage):
  - P1 (passport validity & adding spouse/children): **PASS** (`3.572 s`, `generated`, `qwen3.5:2b-q4_K_M`, `MOI-PASSPORT-2025-V2 [E1]`)
  - P2 (Form 29 free issuance): **FAIL** (`3.592 s`, `rejected/unsupported_claims` → safe fallback, `MOI-PASSPORT-2025-V2`)
- **Test D (`/assistant` Fresh Session — Q6 Driving License Abstention)**: **PASS** (`0.533 s`, `decision_type="safe_abstention"`, `0` citations, `0` gov links in DOM).

### 4. Qwen 2B-Only Performance Comparison (BM25 vs Hybrid BM25+E5)
- **Ollama `qwen3.5:2b-q4_K_M`**: `100% GPU`, `1.6 GB` resident, `CONTEXT: 4096`, cold load `6.528 s`, warm `61.17 tok/s`, TTFT `1.283 s`.
- **BM25 Backend RAG (5 consecutive)**: retrieval `6.59–12.81 ms`, total backend `5.05–6.47 s`, peak VRAM `2,405 MiB`, `0` errors.
- **Hybrid BM25+E5 Backend RAG (5 consecutive)**: retrieval `74.74–86.49 ms`, total backend **`2.57–3.60 s`** (faster because `top_k=3` halves prompt size), peak VRAM **`2,273 MiB`**, peak RAM `13,494.7 MB`, `3/5` `status="generated"`, `0` errors.
- **Website UI Latency (Chrome, Hybrid + Qwen 2B)**: `3.57–5.65 s` warm (`14.79 s` cold load), `0.533 s` safe abstention.

### 5. README & Final Regression Summary
- Updated root [`README.md`](../README.md) to reflect actual local architecture, `qwen3.5:2b-q4_K_M` Ollama setup, Hybrid BM25+E5 configuration, admin `/review` panel, verified-only provenance/provisional-review caveats, measured Qwen 2B performance, and honest limitations.
- **Final Regression**: `pytest backend/tests -q` (**246 passed, 0 failed**), `ruff check backend` (**All checks passed**), `frontend` `npm run build` (**PASS**).
- **Final Verdict**:
  - **MVP Acceptance (strict 5/5 MOSS + all-source LLM pass with Qwen 2B)**: **PARTIAL / FAIL** — Infrastructure, Arabic-aware grounding, Hybrid BM25+E5 integration, all-12-source audit, MOI Passport + MOSS onboarding, Admin `/review` UI, Q6 safe abstention, `246/246` tests, Ruff, frontend build, and README all **PASS**; however, `qwen3.5:2b-q4_K_M` passed strict grounding/citation validation on `3/5` MOSS questions and `1/2` MOI Passport questions in live Chrome (with HAQI's guardrails safely catching the remaining `2/5` + `1/2` and preventing hallucinations).
  - **Production Readiness**: **NOT READY**.


---

## Phase 2 Execution — Official Government Web Search, Complete 12-Source Recovery & Strict Evidence-Only Answering (2026-12-05)

### 1. Runtime & Model Verification
- **Branch**: `transfer/device-b-acceptance-2026-12-05` (baseline HEAD `5f72bd3`, all historical work & reports preserved)
- **Local LLM (Exclusive)**: `qwen3.5:2b-q4_K_M` via Ollama (`http://127.0.0.1:11434/v1`), `LLM_MODE=local`, `LLM_CONTEXT_LENGTH=4096`, `think: false`, zero API key, zero Qwen 4B or external LLM.
- **Retrieval**: `RETRIEVAL_MODE=hybrid` (`BM25` + `intfloat/multilingual-e5-small` via RRF), **14 persisted E5 embeddings** across **7 provisionally verified official sources** and **4 active registered authorities** (`moss`, `moi`, `khadamatmisr`, `nosi`).
- **Official Web Search**: `OFFICIAL_WEB_SEARCH_ENABLED=true`, `OFFICIAL_WEB_SEARCH_PROVIDER=sitemap` (zero external search API keys required; optional `ExternalSearchApiProvider` disabled until valid credentials are configured).

### 2. Complete All-12-Source Audit & Recovery Results
Fixing two verified ingestion defects — (1) percent-encoding non-ASCII Arabic URL paths in `backend/app/modules/ingestion/secure_fetcher.py` (`_encode_request_target`) and (2) SharePoint/Drupal container extraction + Angular `{{...}}` stripping in `backend/app/modules/ingestion/extractors/html_extractor.py` — recovered **5 additional real official government sources** without bypassing any access control or login wall:

| # | `doc_code` | Domain | Final Truthful Classification | Chunks / E5 | Extracted Arabic Chars / Notes |
|---|---|---|---|---|---|
| 1 | `PILOT-MOSS-1` | `moss.gov.eg` | `VERIFIED_OFFICIAL_SOURCE` (provisional) | 5 / 5 | Previously verified Takaful & Karama |
| 2 | `MOI-PASSPORT-2025-V2` | `moi.gov.eg` | `VERIFIED_OFFICIAL_SOURCE` (provisional) | 2 / 2 | Previously verified Egyptian Passport |
| 3 | `MOJ-NOTARY-2025-V1` | `khadamatmisr.gov.eg` | `VERIFIED_OFFICIAL_SOURCE` (provisional) | 1 / 1 | **Recovered** (`264` Arabic chars, `sha=53bce475267101bf`) — General Power of Attorney (`توكيل رسمي عام`) |
| 4 | `NOSI-INSURANCE-NUMBER-LOOKUP` | `nosi.gov.eg` | `VERIFIED_OFFICIAL_SOURCE` (provisional) | 1 / 1 | **Recovered** (`268` Arabic chars, `sha=0b5448969a4f44fb`) |
| 5 | `NOSI-INSURANCE-NUMBER-REGISTRATION` | `nosi.gov.eg` | `VERIFIED_OFFICIAL_SOURCE` (provisional) | 1 / 1 | **Recovered via Arabic URL encoding** (`499` Arabic chars, hotline `16217`, `sha=7f97cc7711d3ae89`) |
| 6 | `NOSI-PENSION-PAYMENT-CHANNEL` | `nosi.gov.eg` | `VERIFIED_OFFICIAL_SOURCE` (provisional) | 1 / 1 | **Recovered** (`194` Arabic chars, `sha=0c7c2beba7db5eaa`) |
| 7 | `NOSI-PENSION-PAYMENT-LOOKUP` | `nosi.gov.eg` | `VERIFIED_OFFICIAL_SOURCE` (provisional) | 3 / 3 | **Recovered** (`1,720` Arabic chars, 15 Digital Egypt services, `sha=5dc4d23d567d4547`) |
| 8 | `MOSS-PENSION-2025-V2` | `moss.gov.eg` | `DUPLICATE_SOURCE` | — | Duplicate of `PILOT-MOSS-1` (not auto-approved) |
| 9 | `CSO-NID-2025-V3` | `publicservices.moi.gov.eg` | `LOGIN_REQUIRED` | — | Redirects to `authenticator.moi.gov.eg` Keycloak login wall |
| 10 | `CSO-CERT-2025-V2` | `moi.gov.eg` | `CONTENT_EXTRACTION_FAILED` | — | Service directory link menu only; no procedural body |
| 11 | `NOSI-INSURANCE-PERIODS` | `nosi.gov.eg` | `CONTENT_EXTRACTION_FAILED` | — | Official page contains empty `Contents` stub |
| 12 | `MOL-EMPLOYMENT-CERTIFICATE-2026` | `mcit.gov.eg` | `OFFICIAL_SOURCE_BUT_FETCH_FAILED` | — | Server-side TLS `SSLV3_ALERT_HANDSHAKE_FAILURE` |

> All 7 provisionally verified sources retain the explicit disclaimer: `PROVISIONAL AI-ASSISTED APPROVAL FOR HAQI MVP ACCEPTANCE TESTING ONLY. NOT A FINAL HUMAN OR INSTITUTIONAL VERIFICATION. SUBJECT TO USER REVIEW AND MODIFICATION.`

### 3. Implemented Architecture Additions
- **Official Government Web Search (`backend/app/modules/search/`)**:
  - `OfficialWebSearchProvider` ABC + `IndexedDocumentsSearchProvider` + `OfficialSitemapSearchProvider` (no external API) + `ExternalSearchApiProvider` (disabled until valid HTTPS URL + key; PII-stripped queries only via `sanitize_search_query`).
  - `OfficialGovernmentSearchService`: reads only active authorities/domains from HAQI's authority registry, enforces HTTPS + DNS label-boundary domain validation + SSRF-protected `fetch_official_url` + TTL caching + rate limits + bounded fetch budgets, rejects login walls/empty pages, and never treats search snippets as evidence.
- **Strict Evidence-Only Claim-Slot Coverage (`backend/app/modules/rag/evidence_coverage.py`)**:
  - `EvidenceCoverageAnalyzer` classifies requested slots (`fees`, `duration`, `documents`, `eligibility`, `income_limit`, `benefit_amount`, `steps`, `payment_method`, `contact_or_location`) into `explicitly_stated`, `explicitly_not_applicable`, `not_mentioned_in_source`, or `no_official_evidence`.
  - Rejects unsupported `"free"` / `"0 جنيه"` LLM claims (`has_unsupported_free_claim`), prevents cross-authority context leakage in `RAGOrchestratorService._generate_llm_answer`, and appends explicit Arabic missing-fact notices only when the user requested an absent fact.
- **Frontend RTL Transparency (`frontend/src/types/api.ts`, `frontend/src/pages/Assistant.tsx`)**:
  - Displays official-source search banner (`تم البحث في المواقع الحكومية الرسمية`) and missing-requested-facts banner (`معلومات طُلبت ولم ترد في المصادر الرسمية المراجَعة`) without exposing internal reasoning, admin credentials, or API keys.

### 4. Live Qwen 2B API Acceptance Results (`haqi_acceptance_20261205`)
- **MOSS (`PILOT-MOSS-1`)**: **4/5 direct Qwen 2B LLM PASS** (`Q1`, `Q3`, `Q4`, `Q5` generated with valid `[E#]` citations; `Q2` safely rejected `unsupported_claims` → verified fallback).
- **MOI Passport (`MOI-PASSPORT-2025-V2`)**: **1/2 direct Qwen 2B LLM PASS** (`P1` `3.10s`, `[E1],[E2]`; `P2` evidence-only missing-steps notice `0.10s`, zero fabrication).
- **Newly Recovered Sources**:
  - `NOSI-PENSION-PAYMENT-LOOKUP`: **Direct Qwen 2B LLM PASS** (`3.47s`, `[E2]`).
  - `MOJ-NOTARY-2025-V1`: Zero cross-authority leakage (`cites=['MOJ-NOTARY-2025-V1']` only; unsupported LLM claim rejected → safe fallback).
  - `NOSI-INSURANCE-NUMBER-REGISTRATION`: Triggered `official_search.search_performed=True` (`7.47s`), safely abstained when local score was below threshold.
- **Explicit Missing-Fact Tests (A–D)**:
  - **Case A (Eligibility present, fees absent)**: `missing=['قيمة الرسوم أو التكلفة']`, zero invented fee (`الرسوم: غير مذكورة في المصدر`). **PASS**.
  - **Case B (Documents present, duration absent)**: `missing=['المدة الزمنية أو مواعيد الإنجاز']`, citing `MOJ-NOTARY-2025-V1`, zero invented duration. **PASS**.
  - **Case C (No supported income limit)**: `0.12s`, `supported_slots=[]`, explicit Arabic missing-fact notice citing `NOSI-PENSION-PAYMENT-CHANNEL`, zero guessed income limit. **PASS**.
  - **Case D (Unrelated driving-license abstention)**: `0.02s`, `safe_abstention`, `0` citations. **PASS**.

### 5. Live Website UI Acceptance Results (Playwright Chromium on `http://localhost:5173/assistant`)
- `dir="rtl"` confirmed; **`CONSOLE_ERRORS=0`** across all 3 tests:
  - **UI Test 1 (MOSS attendance question)**: **PASS** — direct Qwen 2B answer with `[E2]` citation + clickable official `moss.gov.eg` link (`phase2_ui_test1_moss.png`).
  - **UI Test 2 (Missing income limit question)**: **PASS** — rendered explicit Arabic missing-fact statement + new RTL transparency banner (`معلومات طُلبت ولم ترد في المصادر الرسمية المراجَعة: حد الدخل أو الحد الأقصى للراتب`) + clickable `nosi.gov.eg` link (`phase2_ui_test2_missing_fact.png`).
  - **UI Test 3 (Fresh-session driving-license abstention)**: **PASS** — `امتناع آمن (Safe Abstention)` with `0` `.gov.eg` links (`phase2_ui_test3_abstention.png`).

### 6. Automated Regression Verification
- `pytest backend/tests -q`: **258 passed, 0 failed** (including 12 new security, Arabic URL/HTML extraction, official search, and missing-fact A–D tests in `backend/tests/test_official_search_and_evidence_only.py`).
- `ruff check backend`: **All checks passed!**
- `cd frontend && npm run build`: **PASS** (`tsc -b && vite build` in `227 ms`).
- **Production Readiness**: **NOT READY** (individual admin auth, final human source verification, and remaining blocked/login-gated government portals remain open).


---

## Phase 3 Execution — Critical Authority Routing Audit, Remaining 5-Source Audit & Azure Migration Readiness (2026-12-05)

### 1. Critical Authority Routing Regression Fix (`إزاي أطلع شهادة ميلاد لابني؟`)
- **Reproduced Defect**: Asking `إزاي أطلع شهادة ميلاد لابني؟` previously returned `تسجيل رقم تأميني — الهيئة القومية للتأمين الاجتماعي` (`NOSI-INSURANCE-NUMBER-REGISTRATION`).
- **Root Causes Identified**:
  1. `NOSI-INSURANCE-NUMBER-REGISTRATION` mentions `"شهادة الميلاد المميكنة"` as a required supporting document, causing ingestion auto-tagging to assign `intent_tag='birth_certificate'` to a NOSI chunk, and retrieval lacked hard authority/topic filtering.
  2. `OfficialGovernmentSearchService.resolve_target_authorities(...)` used mismatched intent hint keys and fell back to `active_authorities[:2]`.
  3. `ArabicNLPService.analyze_query(...)` inherited `last_intent` on follow-up turns even when an unrelated topic (e.g., driving license) was introduced.
- **Fixes Applied**:
  - Added canonical intent-to-authority and header-topic guard in `backend/app/services/authority_routing.py` (`INTENT_ROUTING_RULES`, `chunk_matches_intent_authority`, `authority_matches_intent`).
  - Wired strict authority/topic filtering into `HybridRetrievalService.retrieve_and_rerank(...)` (`backend/app/services/retrieval_integration.py`) and `OfficialGovernmentSearchService.resolve_target_authorities(...)` (`backend/app/modules/search/service.py`).
  - Added `UNRELATED_TOPIC_CUES` cross-session/cross-turn leakage guard and Arabic phrase variants (`جواز سفر`, `شهادة ميلاد`) in `backend/app/services/nlp_integration.py`.
  - Added `"مركز خدمات مصر — الشهر العقاري والتوثيق"` to `trusted_authorities` in `backend/app/core/config.py`.

### 2. Authority Routing Matrix & Live Website UI Acceptance Results (Qwen 2B + Playwright Chromium on `http://localhost:5173/assistant`)
- **`CONSOLE_ERRORS=0`**, **`dir="rtl"`**, **ZERO cross-authority leakage across all 9 live UI tests**:

| # | Live UI Test Query | Expected Authority | Actual Behavior Observed in Live Website UI | Citations / Links | Result |
|---|---|---|---|---|---|
| 1 | `إزاي أطلع شهادة ميلاد لابني؟` | Civil Status (`MOI/CSO`) | Searched ONLY `Ministry of Interior` (`تم البحث في المواقع الحكومية الرسمية: Ministry of Interior`) → Safe abstention, **ZERO NOSI leakage** (`phase3_ui_birth_cert_fix.png`) | `[]` | **PASS** |
| 2 | `ما هي المستندات المطلوبة لاستخراج جواز السفر؟` | Ministry of Interior | Routed strictly to `MOI-PASSPORT-2025-V2`, zero invented fees/duration | `moi.gov.eg/passports/home/GetPassport` | **PASS** |
| 3 | `ما هي خطوات تسجيل رقم تأميني جديد؟` | NOSI | Routed & searched ONLY `الهيئة القومية للتأمين الاجتماعي` (zero leakage to other authorities; safely abstained when evidence check failed) | `[]` | **SAFE ABSTENTION (No Leakage)** |
| 4 | `ما هي نسبة حضور الأطفال المطلوبة في المدرسة لاستمرار دعم تكافل؟` | MOSS | Direct Qwen 2B Arabic answer (`80%` `[E2]`) + official `moss.gov.eg` citation | `moss.gov.eg/...` | **PASS (Direct LLM)** |
| 5 | `ما هي شروط تجديد رخصة القيادة؟` (same session after MOSS!) | None (Unrelated) | Safe abstention, **ZERO cross-session MOSS leakage** | `[]` | **PASS** |
| 6 | `ما هي المستندات المطلوبة لعمل توكيل رسمي عام؟` | Notary (`khadamatmisr/MOJ`) | Routed & searched ONLY `مركز خدمات مصر — الشهر العقاري والتوثيق` (zero MOI/MOSS/NOSI leakage) | `[]` | **SAFE ABSTENTION (No Leakage)** |
| 7 | `ما هي شروط الاستحقاق وقيمة الرسوم لبرنامج تكافل وكرامة؟` | MOSS (Missing Fees) | `الرسوم: غير مذكورة في المصدر`, zero invented fee | `moss.gov.eg/...` | **PASS** |
| 8 | `ما هي المستندات المطلوبة والمدة الزمنية لعمل توكيل رسمي عام؟` | Notary (Missing Duration) | Displayed `معلومات طُلبت ولم ترد في المصادر الرسمية المراجَعة: المدة الزمنية أو مواعيد الإنجاز`, zero invented duration | `[]` | **PASS** |
| 9 | `ح` (Single-character query) | Clarification | Asked `من فضلك وضّح سؤالك أكثر؛ ما هي الخدمة أو الوثيقة الحكومية التي تستفسر عنها؟` | `[]` | **PASS** |

### 3. Final Evidence-Backed Audit of the 5 Remaining Pending Sources
- **`CSO-CERT-2025-V2`** (`moi.gov.eg/home/directoryservices`): All Civil Status links (`وثيقة ميلاد`, `بطاقة رقم قومى`, `شهادة وفاة`, `قيد عائلى`, `قيد فردى`) are `href="javascript:;"` handlers routing into the authenticated portal; `moi.gov.eg/sitemap.xml` returns homepage HTML. → **`CONTENT_EXTRACTION_FAILED` / `NEEDS_HUMAN_REVIEW`**.
- **`CSO-NID-2025-V3`** (`publicservices.moi.gov.eg`): Redirects to `authenticator.moi.gov.eg` Keycloak OAuth2 login wall. → **`LOGIN_REQUIRED`**.
- **`NOSI-INSURANCE-PERIODS`**: Info page has empty `Contents` stub; query endpoint (`/ar/Services/Pages/Querying/GetAllPeriods.aspx`) redirects to `NOSIError.aspx` (`الدخول غير مسموح — لا يمكنك استخدام الخدمة بدون تسجيل كمستخدم` → `Login.aspx`); `nosi.gov.eg/sitemap.xml` returns HTTP 404. → **`LOGIN_REQUIRED`**.
- **`MOL-EMPLOYMENT-CERTIFICATE-2026`** (`mcit.gov.eg` & `www.mcit.gov.eg`): Server-side TLS `SSLV3_ALERT_HANDSHAKE_FAILURE`. Note: `manpower.gov.eg` redirects to `https://www.labour.gov.eg/` (HTTP 200, live official Ministry of Labour portal for future human-reviewed onboarding). → **`OFFICIAL_SOURCE_BUT_FETCH_FAILED`**.
- **`MOSS-PENSION-2025-V2`**: Duplicate of `PILOT-MOSS-1`. → **`DUPLICATE_SOURCE`**.

### 4. Azure Migration Readiness Assessment (NO DEPLOYMENT)
- Full architecture, model catalog comparison (`Qwen 2B local` vs. `Qwen 3.5 4B/9B hosted` vs. `Microsoft Foundry Serverless MaaS`), Model-Only vs. Full Migration plans, monthly cost estimates (`~$18–$26/mo` Demo, `~$100–$130/mo` Low, `~$308–$496/mo` Medium with Serverless LLM vs. `$400–$1,500+/mo` with 24/7 dedicated GPU), data residency, GPU quota, and rollback plan documented in **`docs/AZURE_MIGRATION_ASSESSMENT.md`**.
- **No Azure resources deployed; no subscription accessed or modified.**
