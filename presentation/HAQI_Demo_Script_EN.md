# HAQI — 5-Minute Live Demonstration Script (English)

**Live Citizen Frontend (Azure):**
`https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io`

**Live Verified Sources Catalog (`/sources`):**
`https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/sources`

**Protected Admin / Source Review Console (`/review` — Microsoft Entra ID):**
`https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review`

> **Pre-Demo Warm-Up (5 minutes before defense):** Open the live frontend and submit one query so the `118 MB` INT8 ONNX E5 model is loaded in warm container memory (~2 s response latency). **Never display or paste a real Entra ID Bearer JWT or secret on screen during the live demo.**

---

## Live Demo Sequence (5 Minutes)

### 0:00 – 0:45 | Citizen RTL Interface & Privacy by Design
1. Open the live homepage and point out the Arabic RTL layout, suggested questions, and independent-project disclaimer.
2. Highlight that citizens do not create accounts or provide National IDs (anonymous HTTP-only session cookie).

### 0:45 – 2:00 | Test 1: Colloquial Egyptian Arabic Query + SSE Streaming + `[E#]` Citations
- **Submit query:** Ask how to issue a replacement for a lost National ID (in Egyptian colloquial Arabic).
- **Highlight to the committee:**
  - Real-time SSE streaming (~2 s response powered by Azure AI `gpt-4.1-mini`).
  - Colloquial-to-official retrieval mapping to verified `khadamatmisr.gov.eg` replacement sources (`KM-NID-*`).
  - Inline `[E1]` / `[E2]` citations and clickable official `.gov.eg` source cards.

### 2:00 – 2:50 | Test 2: Multi-Turn Contextual Follow-Up
- **Submit in the same session:** Ask *"What documents are required?"* without repeating "National ID".
- **Highlight to the committee:** HAQI preserves session context automatically, bypasses single-turn public cache, and returns cited National ID document requirements.

### 2:50 – 3:40 | Test 3: Out-of-Scope Query (Safe Abstention)
- **Submit query:** Ask for today's gold price in Egypt or private bank loan rates.
- **Highlight to the committee:** Immediate, transparent **Safe Abstention** — zero hallucinated facts or invented government claims.

### 3:40 – 4:30 | Test 4: Clean Verified Public Sources Catalog (`/sources`)
1. Navigate to `/sources`.
2. Show the live dynamic counter: **151 active verified official documents across 8 Egyptian government authorities** with **0 rejected sources** (`CSO-NID-2025-V3`, `CSO-CERT-2025-V2`, `MOSS-PENSION-2025-V2`, `MOL-EMPLOYMENT-CERTIFICATE-2026`, and `NOSI-INSURANCE-PERIODS` are completely excluded from public view).

### 4:30 – 5:00 | Test 5: Protected Administration Console (`/review`)
1. Open `/review` and show the **Microsoft Entra ID Bearer JWT** session unlock prompt (`HAQI.Admin` / `HAQI.Reviewer`).
2. Confirm that unauthenticated administrative API requests return `401 Unauthorized` server-side and that no shared admin key exists in production or client-side code.

---

## Offline Backup Plan
If venue internet is unavailable, Slide 26 and Slide 27 contain real screenshots captured directly via Playwright from the deployed Azure `3ec68e0` release (`docs/assets/live_assistant_home.png`, `live_assistant_nid_answer.png`, `live_sources_catalog.png`, `live_assistant_mobile.png`).
