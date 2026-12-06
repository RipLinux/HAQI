# HAQI — Production Performance & Load-Test Report

> **Measured Date:** 2026-12-06 | **Release:** `aaa0cf8` (`haqi-backend:aaa0cf8` + `haqi-frontend:aaa0cf8`) | **Region:** `francecentral` (Apps & AI) + `spaincentral` (PostgreSQL 16 + pgvector)

---

## 1. Before vs. After Production Latency (Measured Live on Azure)

| Metric | BEFORE (`qwen3.5:2b-q4_K_M` on Ollama CPU) | AFTER (`gpt-4.1-mini` Azure AI `francecentral` + Caching) | Improvement |
|---|---:|---:|---:|
| **Mean Fresh Full Answer Latency** | `14.69 s` | `3.17 s` (`2.23 s` warm container) | **4.6x–6.6x faster** |
| **P95 Fresh Full Answer Latency** | `21.50 s` | `5.99 s` (`2.44 s` warm container) | **3.6x–8.8x faster** |
| **LLM Generation Time (`llm_time_ms`)** | `~14,000 ms` | **`870–1,310 ms`** | **>10x faster** |
| **Time to First Token (TTFT)** | `9.12 s` | **`1.53 s`** (streaming) / `1.97 s` (SSE `/chat/stream`) | **6x faster** |
| **Throughput (Tokens/sec)** | `8.5 tok/s` | **`71.3 tok/s`** | **8.4x higher** |
| **Warm Public Cache Latency** | N/A | **`0.96 s`** (`hit=1.0`, $0 LLM token cost) | **15.3x faster** |
| **Hybrid Retrieval (`BM25 + ONNX E5 + pgvector`)** | `212.0 ms` | `210–250 ms` (warm) | Well below `1.5 s` target |
| **Out-of-Scope Rejection (`ret=0ms`, no LLM)** | `1.07 s` | **`0.74 s`** | Zero wasted LLM calls |
| **Direct LLM Grounded Generation Rate (Live UI)** | `8/12 (66.7%)` | **`12/12 (100.0%)`** | **+33.3 pts (0 fallbacks)** |
| **Full 14-Test Playwright Suite Duration** | `5m 41s` | **`1m 13s`** | **4.7x faster** |

---

## 2. Live SSE Streaming Verification (`/api/v1/chat/stream`)
- **HTTP Status:** `200 OK` (`text/event-stream`)
- **Events Delivered:** `9` progressive SSE events (`meta` → `delta` chunks → `done` with full validated `ChatResponse`)
- **First Event Latency:** `1.97 s` | **Total Stream Latency:** `2.03 s`

---

## 3. Realistic Concurrency Load Test (Live Azure `aaa0cf8`)

| Concurrency | Success Rate | P50 Latency | P95 Latency | Max Latency | Error / Timeout Rate |
|---:|---:|---:|---:|---:|---:|
| **1 user** | `1/1 (100%)` | `0.99 s` | `0.99 s` | `0.99 s` | `0%` |
| **5 concurrent users** | `5/5 (100%)` | `1.70 s` | `2.68 s` | `2.68 s` | `0%` |
| **10 concurrent users** | `10/10 (100%)` | `2.84 s` | `4.70 s` | `4.70 s` | `0%` |

---

## 4. Database & Cross-Region Latency Assessment
- `ca-haqi-backend-demo` (`francecentral`) ↔ `pg-haqi-demo-esp-grjjly` (`spaincentral`) full Hybrid BM25 + E5 `pgvector` retrieval averages **`210–250 ms`** (including network RTT + SQL + cosine similarity), far below the `1.5 s` target. Relocating PostgreSQL is unnecessary and avoids migration risk.

---

## 5. Monthly Cost Optimization (`Azure for Students`, Spending Limit Preserved)
- Scaling `ca-haqi-ollama-demo` to `minReplicas: 0` (`$0/mo` standby fallback) and switching primary inference to pay-per-token `gpt-4.1-mini` (`~$0.80 / 1,000 HAQI queries`, `$0` idle) **reduces estimated monthly Azure cost from `~$35–$48/mo` down to `~$22–$25/mo`** (`PostgreSQL B1ms ~$16.09` + `ACR Basic $5.00` + `Azure AI pay-per-token ~$0.50–$2.00` + `scale-to-zero ACA/KV/Blob <$2`).
