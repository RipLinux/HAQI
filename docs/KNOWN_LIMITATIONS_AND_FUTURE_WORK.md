# HAQI (حقي) — Known Limitations & Future Work

In keeping with strict engineering transparency, this document records the verified boundaries of the current `v1.0.0-rc1` (`aaa0cf8`) production release and the prioritized roadmap for future iterations.

---

## 1. Current Known Limitations

| Area | Limitation | Current Mitigation |
| --- | --- | --- |
| **Legal Sign-Off** | All `151` verified `.gov.eg` documents currently carry a provisional AI-assisted acceptance approval marker (`PROVISIONAL AI-ASSISTED APPROVAL FOR HAQI MVP ACCEPTANCE TESTING ONLY`). | Explicit disclaimer stored in `source_review_events` and surfaced in documentation; formal domain-expert review required before official public launch. |
| **No Transactional Execution** | HAQI cannot submit government forms, book appointments, pay fees, or query personal citizen records. | Provides direct clickable links to the official `.gov.eg` portal for execution. |
| **Authority Coverage Scope** | Currently covers **8 Egyptian authorities** (`151` verified documents). Services outside those authorities (e.g., certain governorate-specific municipal permits or military conscription nuances) trigger Safe Abstention. | Safe Abstention prevents hallucination; ingestion pipeline supports adding new `.gov.eg` authorities cleanly. |
| **Cold-Start Latency** | After idle Container App scale-down, the first request takes ~`3–5 s` while loading the baked `118 MB` INT8 ONNX E5 model into memory. | Warm steady-state requests complete in `2.23 s` fresh / `0.96 s` cached; `minReplicas: 1` eliminates cold starts during live demos. |
| **In-Process Cache Scope** | `query_embedding_cache` and `public_answer_cache` live in-process per backend replica rather than in a shared Redis cluster. | Appropriate for single-replica student budget (~`$22–$25/mo`); easily swappable for Azure Cache for Redis when horizontally scaling. |
| **Voice & OCR Input** | Text-only Arabic chat interface; no voice input or document-photo OCR yet. | Planned for Phase 2 roadmap below. |

---

## 2. Prioritized Future Work

1. **Formal Domain-Expert Governance & Continuous Freshness**:
   - Scheduled weekly `.gov.eg` change detection (`SHA-256` diffing on `document_content_versions`) with automated reviewer alerts when official fees or decrees change.
2. **Expanded Egyptian Authority Coverage**:
   - Onboard Ministry of Health, Ministry of Education, Real Estate Publicity (*الشهر العقاري*), and additional governorate portals.
3. **Distributed Caching & Horizontal Scaling**:
   - Replace in-process TTL cache with Azure Cache for Redis and enable multi-replica Container Apps auto-scaling.
4. **Arabic Voice & Accessibility**:
   - Add Egyptian Arabic speech-to-text (STT) and text-to-speech (TTS) for elderly and low-literacy citizens.
5. **Multilingual Citizen Support**:
   - Optional English guidance mode for residents and tourists interacting with Egyptian public services, grounded in the same verified `.gov.eg` evidence base.
