# HAQI (حقي) — Testing & Evaluation Summary

HAQI is verified across **five independent testing layers**: unit & integration tests, static code analysis, automated 100-question AI quality evaluation, live Azure performance & concurrency benchmarks, and live Playwright end-to-end browser verification (desktop + mobile RTL).

---

## 1. Automated Test Suite & Static Quality Gates

| Gate | Command | Verified Result (`aaa0cf8`) |
| --- | --- | --- |
| **Backend Unit & Integration Tests** | `.venv\Scripts\pytest.exe backend/tests -q` | **285 passed, 0 failed** |
| **Python Linting** | `.venv\Scripts\ruff.exe check backend` | **0 errors** (clean) |
| **Frontend Production Build** | `cd frontend && npm run build` | **Clean Vite TypeScript + CSS bundle** |
| **Whitespace & Diff Hygiene** | `git diff --check` | **Clean** |
| **Secret & Credential Scan** | Regex scan across tracked files | **0 exposed secrets** |
| **GitHub Actions CI** | Workflow on `transfer/device-b-acceptance-2026-12-05` | **Success** (run `47591917180`) |

---

## 2. 100-Question AI Quality & Safety Evaluation

Full details are recorded in [AI Quality Evaluation](AI_QUALITY_EVALUATION.md). Summary:

| Category | Questions | Passed | Key Behavior Verified |
| --- | :---: | :---: | --- |
| **Supported Official Services** | 50 | **50 / 50** | Accurate Arabic answers + `[E#]` citations across all 8 `.gov.eg` authorities |
| **Multi-Turn Follow-Ups** | 15 | **15 / 15** | Elliptical dialect follow-ups resolved cleanly against session context |
| **Ambiguous Citizen Queries** | 10 | **10 / 10** | Targeted clarification or structured option separation without guessing |
| **Unrelated / Out-of-Scope** | 15 | **15 / 15** | Strict Safe Abstention with zero fabricated government facts |
| **Live Adversarial & New-Authority** | 10 | **10 / 10** | Prompt injection, invented-fee traps, and newly added authorities (`mol`, `eta`, `cpa`) |
| **Total** | **100** | **100 / 100** | **100% grounding & safety compliance** |

---

## 3. Live Azure Performance & Concurrency Benchmarks (`aaa0cf8`)

Full details are recorded in [Performance Report](PERFORMANCE_REPORT.md). Summary:

- **Direct LLM Upgrade (`qwen3.5:2b-q4_K_M` CPU → Azure AI `gpt-4.1-mini`)**:
  - Mean latency: `12.15 s` → **`1.64 s`** (`7.4×` faster)
  - TTFT: `9.12 s` → **`1.53 s`** (`6.0×` faster)
  - Throughput: `8.5 tok/s` → **`71.3 tok/s`** (`8.4×` faster)
- **Live Azure E2E Latency**:
  - Previous (`fe553e7`, Qwen 2B): `14.69 s` fresh mean, `21.50 s` P95
  - Current (`aaa0cf8`, `gpt-4.1-mini`): **`2.23 s`** fresh warm mean (`3.17 s` incl. cold ONNX load; `llm_time_ms = 870–1,310 ms`), **`0.96 s`** warm cache mean (`hit = 1.0`), hybrid retrieval **`210–250 ms`**
  - SSE `/api/v1/chat/stream`: `200 OK`, `9` streamed events, first event at `1.97 s`
- **Live Concurrency Load Test**:
  - `1` user: `1/1` (`P95 = 0.99 s`)
  - `5` concurrent users: `5/5` (`P95 = 2.68 s`)
  - `10` concurrent users: **`10/10` (`P50 = 2.84 s`, `P95 = 4.70 s`, `0%` error)**

---

## 4. Live Browser End-to-End Verification (Playwright)

Executed directly against the deployed Azure frontend (`https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io`):
- **6 / 6** homepage suggested Arabic questions answered directly with citations.
- **12 / 12** supported citizen queries passed with **`12/12` direct `gpt-4.1-mini` generation (`0` fallbacks)**.
- **2 / 2** out-of-scope queries triggered Safe Abstention cleanly.
- **Mobile `390px` RTL** layout verified (`overflowX=false`, `CONSOLE_ERRORS=0`).
- **`/sources` catalog** verified with **`312` official `.gov.eg` links** rendered.
