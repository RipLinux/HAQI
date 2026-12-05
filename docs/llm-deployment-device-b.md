# HAQI – Device B Hardware Acceptance, Benchmarking & Embedding Evaluation Runbook

> **Validation Status:** **PENDING on Device B.**
> Device A implementation and automated validation are complete (223 backend tests passed, Ruff passed, frontend production build passed). Do **not** claim production readiness until all Device B acceptance checks and benchmarks below are executed and recorded.

---

## 1. Target Hardware & Verified Model Tags

- **Device B Hardware:** Windows 11, NVIDIA RTX 3050 Laptop GPU (4 GB VRAM), 16 GB System RAM.
- **Primary Model (verified on `ollama.com/library/qwen3.5/tags`):** `qwen3.5:2b-q4_K_M`
- **Fallback Model (lower-resource hardware):** `qwen3.5:0.8b`
- **Privacy Invariant:** Local mode (`LLM_MODE=local`) requires no API key, performs zero external inference calls, and never falls back to an external API if Ollama fails.

---

## 2. Step-by-Step Execution Guide (Windows PowerShell)

### Step 2.1 – Install Ollama & Pull Model
```powershell
# 1. Verify Ollama after installing from https://ollama.com/download
ollama --version

# 2. Pull the verified primary model (optional fallback: ollama pull qwen3.5:0.8b)
ollama pull qwen3.5:2b-q4_K_M

# 3. Record exact download size
ollama list
```
**Expected output:** `ollama --version` prints version info; `ollama list` lists `qwen3.5:2b-q4_K_M` with exact size in GB.

### Step 2.2 – Verify Local OpenAI-Compatible Server (No API Key)
```powershell
# Verify /v1/models responds locally without any Authorization header
Invoke-RestMethod -Uri "http://127.0.0.1:11434/v1/models" | ConvertTo-Json -Depth 4
```
**Expected output:** JSON `data` array containing `"id": "qwen3.5:2b-q4_K_M"`.

### Step 2.3 – Direct Local Arabic Smoke Test (No API Key)
```powershell
$body = @{
    model = "qwen3.5:2b-q4_K_M"
    messages = @(
        @{ role = "system"; content = "أجب باختصار وبالعربية فقط." }
        @{ role = "user"; content = "ما هي عاصمة مصر؟" }
    )
    max_tokens = 64
    temperature = 0.1
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:11434/v1/chat/completions" `
    -ContentType "application/json; charset=utf-8" `
    -Body ([System.Text.Encoding]::UTF8.GetBytes($body)) | ConvertTo-Json -Depth 5
```
**Expected output:** `choices[0].message.content` returns a valid Arabic response (`القاهرة`) with zero external network calls.

### Step 2.4 – Start HAQI Backend Connected to Local Ollama (Scenario 1: All-in-One on Device B)
```powershell
Set-Location "<PATH_TO_HAQI>\backend"

# Generate a fresh local admin key in memory (never commit or expose)
$bytes = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$env:ADMIN_API_KEY = [System.BitConverter]::ToString($bytes).Replace('-', '').ToLower()

$env:ENVIRONMENT = "development"
$env:DATABASE_URL = "postgresql+psycopg2://haqi_dev:haqi_dev_local_pass@127.0.0.1:5433/haqi_dev"
$env:LLM_MODE = "local"
$env:LLM_BASE_URL = "http://127.0.0.1:11434/v1"
$env:LLM_MODEL = "qwen3.5:2b-q4_K_M"
$env:LLM_API_KEY = ""
$env:LLM_TIMEOUT = "60"
$env:LLM_MAX_TOKENS = "512"
$env:LLM_CONTEXT_LENGTH = "4096"

# Verify health and LLM status in a second terminal after starting uvicorn:
uvicorn main:app --host 127.0.0.1 --port 8000
```

Verify backend readiness and admin LLM connection test:
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/ready"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/admin/llm/status" -Headers @{ "X-Admin-Key" = $env:ADMIN_API_KEY }
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/admin/llm/test-connection" -Headers @{ "X-Admin-Key" = $env:ADMIN_API_KEY }
```
**Expected output:**
- `/ready`: `{"status":"ready","database_engine":"postgresql_sqlalchemy"}`
- `/admin/llm/status`: `mode: "local"`, `provider_id: "ollama"`, `model_id: "qwen3.5:2b-q4_K_M"`, `api_key_configured: false`
- `/admin/llm/test-connection`: `reachable: true`, `model_available: true`, `error_code: null`

### Step 2.5 – Optional Scenario 2: Private LAN Connectivity (Backend on Device A, Ollama on Device B)
Never expose Ollama to the public internet. **Preferred method — SSH tunnel** (keeps Ollama strictly on `127.0.0.1:11434` on Device B):
```powershell
# Run on Device A (forwards Device A 127.0.0.1:11434 -> Device B 127.0.0.1:11434 over encrypted SSH)
ssh -N -L 127.0.0.1:11434:127.0.0.1:11434 <user>@<DEVICE_B_LAN_IP>
```
If using direct private LAN instead of SSH:
1. On Device B, bind strictly to Device B's LAN IP (not `0.0.0.0`):
   ```powershell
   $env:OLLAMA_HOST = "<DEVICE_B_LAN_IP>:11434"
   ollama serve
   ```
2. Restrict Windows Defender Firewall inbound TCP `11434` **exclusively** to `<DEVICE_A_LAN_IP>` on the **Private** network profile only.
3. On Device A, set `$env:LLM_BASE_URL = "http://<DEVICE_B_LAN_IP>:11434/v1"` and run `POST /api/v1/admin/llm/test-connection`.

---

## 3. Acceptance Test Procedure (Exact Approved Questions)

Ensure `PILOT-MOSS-1` is `verified` in the target local dev database (`GET /api/v1/documents`). Run all 6 exact questions against `POST http://127.0.0.1:8000/api/v1/chat`:

```powershell
$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
$questions = @(
    "ما هي شروط تعليم الأبناء وسنهم في برنامج تكافل وكرامة؟",
    "ما هي نسبة حضور الأطفال في المدارس المطلوبة؟",
    "ما هي المستندات المطلوبة للتقديم؟",
    "ما هو شرط الدخل الشهري في برنامج كرامة؟",
    "ما هي موانع الاستبعاد المتعلقة بالتعليم الخاص والسفر؟",
    "ما هي خطوات ورسوم تجديد رخصة القيادة الخاصة؟"
)

foreach ($q in $questions) {
    $payload = @{ question = $q } | ConvertTo-Json -Depth 3
    $res = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/chat" `
        -Headers @{ "Origin" = "http://localhost:5173" } `
        -ContentType "application/json; charset=utf-8" `
        -WebSession $session `
        -Body ([System.Text.Encoding]::UTF8.GetBytes($payload))
    Write-Output "=== Q: $q ==="
    Write-Output "decision_type: $($res.decision_type) | citations: $($res.citations.Count)"
    Write-Output "answer: $($res.answer)"
    $res.citations | Select-Object doc_code, chunk_id, page_number, verification_status, original_url | Format-Table -AutoSize
}
```

**Expected outputs:**
- **Questions 1–5 (`PILOT-MOSS-1`):** Clear Arabic answer grounded strictly in verified MOSS evidence; citations reference official `https://www.moss.gov.eg/...` URL, valid `doc_code` and `chunk_id`, `verification_status: "verified"`, and `page_number: null` (never fabricated). No invented fees, dates, or procedures.
- **Question 6 (unrelated driving license):** `decision_type: "safe_abstention"`, `citations: 0`, zero fabricated fees or steps.
- **Connection Failure Test:** Temporarily stop Ollama (`Stop-Process -Name ollama -ErrorAction SilentlyContinue`), re-run `POST /api/v1/admin/llm/test-connection` (must return `reachable: false`, `error_code: "connection_error"`), and send one chat query (must fail safely / fall back to deterministic grounded behavior without making any external API request). Restart Ollama afterward.

---

## 4. Performance Benchmarking Commands & Results Template

### 4.1 Measure GPU VRAM, Offloading, Load Time, TTFT, Tokens/sec & RAM
Run in Terminal 1 (live GPU monitor):
```powershell
nvidia-smi --query-gpu=timestamp,memory.used,memory.total,utilization.gpu --format=csv -l 1
```
Run in Terminal 2 (cold load + sequential timings via Ollama native `/api/generate` metrics):
```powershell
# Unload first to guarantee cold start measurement
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:11434/api/generate" `
    -ContentType "application/json" `
    -Body '{"model":"qwen3.5:2b-q4_K_M","keep_alive":0}' | Out-Null

$prompt = @{
    model = "qwen3.5:2b-q4_K_M"
    prompt = "لخص شروط حضور الأطفال في المدارس لبرنامج تكافل وكرامة في جملتين بالعربية."
    stream = $false
    options = @{ num_ctx = 4096; num_predict = 256; temperature = 0.1 }
} | ConvertTo-Json -Depth 4

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$r = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:11434/api/generate" `
    -ContentType "application/json; charset=utf-8" `
    -Body ([System.Text.Encoding]::UTF8.GetBytes($prompt))
$sw.Stop()

# Check GPU offloading split (GPU % vs CPU %)
ollama ps

[PSCustomObject]@{
    cold_load_s     = [math]::Round($r.load_duration / 1e9, 2)
    prompt_eval_s   = [math]::Round($r.prompt_eval_duration / 1e9, 2)
    gen_tokens      = $r.eval_count
    gen_s           = [math]::Round($r.eval_duration / 1e9, 2)
    tokens_per_sec  = [math]::Round($r.eval_count / ($r.eval_duration / 1e9), 2)
    total_wall_s    = [math]::Round($sw.Elapsed.TotalSeconds, 2)
} | Format-List
```

### 4.2 Two-Request Concurrency & Stability Test (5 Repeated Runs)
```powershell
# 2 concurrent requests
$job1 = Start-Job -ScriptBlock {
    Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:11434/v1/chat/completions" `
        -ContentType "application/json; charset=utf-8" `
        -Body ([System.Text.Encoding]::UTF8.GetBytes('{"model":"qwen3.5:2b-q4_K_M","messages":[{"role":"user","content":"ما هو برنامج تكافل وكرامة؟"}],"max_tokens":128}'))
}
$job2 = Start-Job -ScriptBlock {
    Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:11434/v1/chat/completions" `
        -ContentType "application/json; charset=utf-8" `
        -Body ([System.Text.Encoding]::UTF8.GetBytes('{"model":"qwen3.5:2b-q4_K_M","messages":[{"role":"user","content":"اذكر أهمية التعليم الأساسي باختصار."}],"max_tokens":128}'))
}
$sw = [System.Diagnostics.Stopwatch]::StartNew()
Wait-Job $job1, $job2 | Receive-Job | Out-Null
$sw.Stop()
Remove-Job $job1, $job2
Write-Output "2 concurrent requests completed in $([math]::Round($sw.Elapsed.TotalSeconds, 2)) s"

# Stability: 5 repeated sequential requests
1..5 | ForEach-Object {
    $t = Measure-Command {
        Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:11434/v1/chat/completions" `
            -ContentType "application/json; charset=utf-8" `
            -Body ([System.Text.Encoding]::UTF8.GetBytes('{"model":"qwen3.5:2b-q4_K_M","messages":[{"role":"user","content":"لخص شروط الاستحقاق في جملة."}],"max_tokens":96}')) | Out-Null
    }
    Write-Output "Run $_ : $([math]::Round($t.TotalSeconds, 2)) s"
}
```

### 4.3 Benchmark Results Template (Fill with Actual Device B Measurements)

| Metric | Primary (`qwen3.5:2b-q4_K_M`) | Fallback (`qwen3.5:0.8b`, if tested) | Notes / Tool Used |
|---|---|---|---|
| Model download size (GB) | _PENDING_ | _PENDING_ | `ollama list` |
| Cold model load time (s) | _PENDING_ | _PENDING_ | `load_duration / 1e9` |
| Time to First Token / Prompt eval (s) | _PENDING_ | _PENDING_ | `prompt_eval_duration / 1e9` |
| Generation speed (tokens/sec) | _PENDING_ | _PENDING_ | `eval_count / (eval_duration / 1e9)` |
| Total wall-clock time per answer (s) | _PENDING_ | _PENDING_ | `Stopwatch` |
| Peak GPU VRAM (MB / 4096 MB) | _PENDING_ | _PENDING_ | `nvidia-smi` |
| GPU offloading split (% GPU / % CPU) | _PENDING_ | _PENDING_ | `ollama ps` |
| Peak System RAM (GB / 16 GB) | _PENDING_ | _PENDING_ | Task Manager / `Get-Process ollama` |
| 2 concurrent requests wall time (s) & stability | _PENDING_ | _PENDING_ | PowerShell `Start-Job` |
| 5 repeated runs stability (pass/fail, drift) | _PENDING_ | _PENDING_ | Sequential loop |

---

## 5. Separate Embedding Evaluation Procedure (Do Not Replace Active Retrieval Yet)

Do **not** change `EMBEDDING_MODEL_ID` in production or replace BM25 until a controlled benchmark on Device B demonstrates measurable retrieval gain without weakening verified-only filtering or citation grounding.

### Candidate Model
- **`intfloat/multilingual-e5-small`** (MIT license, 384 dimensions, ~470 MB RAM FP32 / ~240 MB VRAM FP16, compatible with HAQI's `SentenceTransformerProvider` and PostgreSQL `pgvector`).

### Controlled 3-Way Comparison (Isolated Disposable PostgreSQL DB)
1. **Baseline A – BM25-only:** `EMBEDDING_MODEL_ID=""` (current active mode).
2. **Variant B – Semantic-only (E5 Small):** Embed all verified `PILOT-MOSS-1` chunks (and benchmark corpus) using `intfloat/multilingual-e5-small`, query `search_semantic_chunks()` with cosine distance.
3. **Variant C – Hybrid BM25 + E5 Small (RRF):** Run `HybridRetrievalService` with `EMBEDDING_MODEL_ID=intfloat/multilingual-e5-small`.

### Required Comparison Metrics (All 5 `PILOT-MOSS-1` Questions + 1 Driving-License Negative Test)
- **Top-1 / Top-3 chunk recall:** Does Chunk 2 (`80%` attendance, `18: 26 سنه`), Chunk 3 (private school / travel exclusions), Chunk 4 (`"1800 جنية"` income), and Chunk 5 (required documents) rank in Top-1 / Top-3?
- **Verified-only & provenance integrity:** 0 unverified, rejected, outdated, or stale-hash chunks returned.
- **Negative-query abstention:** Driving-license query still triggers `safe_abstention` with 0 citations.
- **Latency & memory overhead:** Embedding model RAM/VRAM + query latency (ms) alongside Ollama on 4 GB VRAM / 16 GB RAM.
- **Decision rule:** Enable `intfloat/multilingual-e5-small` only if Hybrid RRF improves Top-1/Top-3 recall on `PILOT-MOSS-1` over BM25-only, keeps negative-query abstention at 100%, and stays within Device B's 16 GB RAM / 4 GB VRAM budget.

---

## 6. Device B Acceptance Pass/Fail Checklist

| # | Acceptance Check | Pass / Fail |
|---|---|---|
| 1 | Ollama installed and `qwen3.5:2b-q4_K_M` listed via `ollama list` | `[ ] PENDING` |
| 2 | `GET /v1/models` and direct Arabic inference succeed locally with no API key and no external traffic | `[ ] PENDING` |
| 3 | `GET /api/v1/admin/llm/status` and `POST /api/v1/admin/llm/test-connection` succeed without exposing secrets | `[ ] PENDING` |
| 4 | Q1–Q5 (`PILOT-MOSS-1`) return grounded, accurate Arabic answers citing verified `PILOT-MOSS-1` chunks (`page_number: null`) | `[ ] PENDING` |
| 5 | Q6 (driving license renewal) triggers `safe_abstention` with 0 citations and no fabricated fees | `[ ] PENDING` |
| 6 | Stopping Ollama produces `connection_error` and never triggers automatic external API fallback | `[ ] PENDING` |
| 7 | Sequential + 2 concurrent requests + 5 repeated runs complete without OOM or crash on RTX 3050 (4 GB VRAM) / 16 GB RAM | `[ ] PENDING` |
| 8 | *(If Scenario 2 used)* LAN connectivity works via SSH tunnel or IP-restricted firewall with zero public exposure | `[ ] PENDING` |

---

## 7. Remaining Production Blockers & Final Go / No-Go Criteria

### Remaining Production Blockers
1. **Device B hardware validation not yet executed** (Ollama inference, Arabic quality, VRAM/RAM/latency benchmarks).
2. **Production embedding model not yet selected/evaluated** (BM25-only mode under-ranks raw ingested `PILOT-MOSS-1` sub-chunks vs. intent-boosted seeded chunks).
3. **Individual administrator authentication not implemented** (`reviewer_id` remains an unauthenticated audit label behind shared `ADMIN_API_KEY`).
4. **Additional official government authorities unresolved** (MOJ Angular SPA, Ministry of Labour incomplete TLS chain, MOI Civil Status SPA).

### Final Acceptance Decision Criteria (Go / No-Go for Device B Phase)
- **PASS (Accept Device B Local LLM Integration):** Checks #1–#7 all PASS, zero fabricated procedures/fees/citations, safe abstention holds on Q6, and latency/VRAM/RAM stay stable under sequential and 2-request concurrent load.
- **FALLBACK TO `qwen3.5:0.8b`:** If `qwen3.5:2b-q4_K_M` exceeds latency/VRAM limits under 2 concurrent requests, repeat Sections 3–4 with `qwen3.5:0.8b` and compare Arabic grounding quality.
- **NO-GO (Block Production Claim):** Any fabricated citation/procedure, failure to abstain on Q6, secret leakage, unintended external network call in `local` mode, or unstable OOM crashes.
