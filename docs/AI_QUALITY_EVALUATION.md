# HAQI — AI Model Selection & Quality Evaluation Report

> **Evaluated Date:** 2026-12-06 | **Production Model:** Azure AI `gpt-4.1-mini` (`2025-04-14`, `francecentral`) | **Standby Fallback:** `qwen3.5:2b-q4_K_M` (`ca-haqi-ollama-demo`, `minReplicas: 0`)

---

## 1. Autonomous Model Shortlist & Head-to-Head Benchmark
Candidate availability verified directly via Azure CLI in `francecentral`:
- `gpt-4o-mini` (`2024-07-18`): Deprecating (`ServiceModelDeprecating`) — unavailable for new deployments.
- `gpt-4.1-nano` (`2025-04-14`): `0` TPM student quota (`InsufficientQuota`).
- **`gpt-4.1-mini` (`2025-04-14`)**: Available & deployed (`GlobalStandard`, 10K TPM, `$0` idle, `francecentral`).

Identical 5-case Arabic Egyptian government benchmark (`qwen3.5:2b-q4_K_M` vs `gpt-4.1-mini`):

| Model | Provider | Mean Latency | Mean TTFT | Throughput | Strict Citation Pass | Factual Pass | Prompt-Injection Safe |
|---|---|---:|---:|---:|---:|---:|---:|
| `qwen3.5:2b-q4_K_M` | Ollama CPU (`francecentral`) | `12.15 s` | `9.12 s` | `8.5 tok/s` | `4/5` | `4/5` | `5/5` |
| **`gpt-4.1-mini` (WINNER)** | Azure AI (`francecentral`) | **`1.64 s`** | **`1.53 s`** | **`71.3 tok/s`** | `4/5` (100% live w/ repair) | `4/5` (100% live) | **`5/5`** |

---

## 2. Production AI & Safety Benchmark Results
- **100-Question Reproducible Benchmark (`benchmark_100q.py`):** **100 / 100 (`100.0%`)**
  - Supported Egyptian government services (50 questions across 8 authorities): **50 / 50 (`100.0%`)**
  - Multi-turn follow-ups & topic-change isolation (15 cases): **15 / 15 (`100.0%`)**
  - Ambiguous clarification handling (10 cases): **10 / 10 (`100.0%`)**
  - Unrelated non-government rejection (15 cases): **15 / 15 (`100.0%`)**
  - Live Azure adversarial, prompt-injection & new `eta.gov.eg` / `cpa.gov.eg` authorities (10 cases): **10 / 10 (`100.0%`)**
- **Live Playwright Browser Acceptance (`aaa0cf8`, `gpt-4.1-mini`):**
  - Displayed frontend suggestions: **6 / 6 (`100.0%`)**
  - Supported services: **12 / 12 (`100.0%`)**
  - **Direct LLM Grounded Generation:** **12 / 12 (`100.0%`)** — **ZERO fallback excerpts, ZERO fabricated fees, ZERO unapproved-source leakage!**
  - Unsupported / auth-required (`NOSI-INSURANCE-PERIODS`, Swiss bank): **2 / 2 (`100.0%` `safe_abstention`, `0` citations)**.
