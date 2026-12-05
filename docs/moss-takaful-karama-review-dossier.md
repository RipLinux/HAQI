# Human Review Dossier – PILOT-MOSS-1 (Takaful & Karama)

> **Current Verification Status:** `pending_review` (Candidate source — **NOT** human-reviewed, **NOT** verified, **NOT** eligible for active RAG retrieval).
>
> **Purpose:** Enable an authorized human reviewer to compare HAQI's extracted text against the live official Ministry of Social Solidarity webpage and record an explicit `verified`, `rejected`, or `outdated` decision via `POST /api/v1/documents/{doc_code}/reviews`.

---

## 1. Source Identity & Dual-Fingerprint Provenance

| Field | Value |
|---|---|
| **Document Code (Pilot)** | `PILOT-MOSS-1` |
| **Publishing Authority** | Ministry of Social Solidarity (`authority_id: moss`) |
| **Official Domain Allowlist** | `moss.gov.eg` (Authority status in `authority_pilot.json`: `inactive`) |
| **Official Portal URL** | `https://www.moss.gov.eg/` |
| **Registered Canonical URL** | `https://www.moss.gov.eg/%D8%A7%D9%84%D8%AE%D8%AF%D9%85%D8%A7%D8%AA/%D8%A7%D9%84%D8%AD%D9%85%D8%A7%D9%8A%D8%A9-%D8%A7%D9%84%D8%A7%D8%AC%D8%AA%D9%85%D8%A7%D8%B9%D9%8A%D8%A9/%D8%A7%D9%84%D8%A5%D8%AF%D8%A7%D8%B1%D8%A9-%D8%A7%D9%84%D8%B9%D8%A7%D9%85%D8%A9-%D9%84%D9%84%D8%AF%D8%B9%D9%85-%D8%A7%D9%84%D9%86%D9%82%D8%AF%D9%8A-%D8%A3%D9%88%D9%84%D8%A7-%D8%A8%D8%B1%D9%86%D8%A7%D9%85%D8%AC-%D8%A7%D9%84%D8%AF%D8%B9%D9%85-%D8%A7%D9%84%D9%86%D9%82%D8%AF%D9%8A-%D8%A7%D9%84%D9%85%D8%B4%D8%B1%D9%88%D8%B7-%D8%AA%D9%83%D8%A7%D9%81%D9%84-%D9%88%D9%83%D8%B1%D8%A7%D9%85%D8%A9/` |
| **Final Resolved URL** | `https://www.moss.gov.eg/%d8%a7%d9%84%d8%ae%d8%af%d9%85%d8%a7%d8%aa/%d8%a7%d9%84%d8%ad%d9%85%d8%a7%d9%8a%d8%a9-%d8%a7%d9%84%d8%a7%d8%ac%d8%aa%d9%85%d8%a7%d8%b9%d9%8a%d8%a9/%d8%a8%d8%b1%d9%86%d8%a7%d9%85%d8%ac-%d8%a7%d9%84%d8%af%d8%b9%d9%85-%d8%a7%d9%84%d9%86%d9%82%d8%af%d9%8a-%d8%a7%d9%84%d9%85%d8%b4%d8%b1%d9%88%d8%b7-%d8%aa%d9%83%d8%a7%d9%81%d9%84-%d9%88%d9%83%d8%b1%d8%a7%d9%85%d8%a9-%d8%a7%d9%84%d8%a5%d8%af%d8%a7%d8%b1%d8%a9-%d8%a7%d9%84%d8%b9%d8%a7%d9%85%d8%a9-%d9%84%d9%84%d8%af%d8%b9%D9%85-%D8%A7%D9%84%D9%86%D9%82%D8%AF%D9%8A/` (intra-domain HTTPS redirect validated against `moss.gov.eg`) |
| **Registered Title** | برنامج الدعم النقدي المشروط تكافل وكرامة |
| **Extracted HTML `<title>`** | `◆ برنامج الدعم النقدي المشروط (تكافل وكرامة) {الإدارة العامة للدعم النقدي}` |
| **HTTP Status & Content-Type** | `200 OK`, `text/html`, `50,851` bytes |
| **Publication / Last Updated / Version** | Not stated on page (`publication_date: null`, `last_updated: null`, `version: "unreported"`) |
| **Observed `raw_response_sha256`** | Fetch 1: `e8fb2dbd2b8e0e5e64bca92c2e0ddda7669bc3ad29f3052d61d2f08af5ecaff8`<br>Fetch 2: `c2bc7b45c48a9246d0e5a4bb00fa4976c6a61cb3243ebbba8bd576082ea8b065` |
| **Review-Bound Fingerprint (`extracted_content_sha256`)** | Computed deterministically over conservatively normalized extracted text (migration `9e2f4a7c8b10`); remains stable across dynamic HTML token changes and invalidates review on any change to Arabic text, numerals, fees, dates, or procedural wording. |
| **Storage State** | Fetched and extracted in an isolated disposable SQLite database (cleaned up after inspection). **Not** persisted to `haqi_local.db` or any production/persistent database. |

---

## 2. Extraction Summary & Quality Metrics

- **Page count:** `1` HTML page (`pages_with_text: 1`, `empty_pages: 0`)
- **Character counts:** `4,175` total extracted characters (`3,255` Arabic characters)
- **Chunks:** `5` chunks (`chunk_size=1000`, `overlap=150`)
- **Replacement characters (`U+FFFD`):** `0`
- **Explicit BiDi control characters (`U+200E/F`, `U+202A-E`, `U+2066-9`):** `0`
- **Quality flags:** `["rtl_reading_order_manual_review"]`, `reading_order_review_required: true`, `manual_review_required: true`

---

## 3. Per-Chunk Human Review Package

*(Full copyrighted text is intentionally omitted; reviewers must compare each chunk against the live official MOSS page. Chunk IDs below are from the pilot snapshot; when re-ingested under `9e2f4a7c8b10`, chunk IDs bind to `extracted_content_sha256`.)*

### Chunk 1
- **Pilot Chunk ID:** `fdfd6e1c4c897e0100b5e9295fc5b7f726c719c424e69fddbba050df35edd466`
- **Page Reference:** `null` (HTML single-page) | **Length:** `996` chars
- **Preview:** `هذة الخدمة مقدمة من الوزارة لسهولة و تسريع خدمات المواطنين الرئيسية الخدمات الحماية الاجتماعية ◆ برنامج الدعم النقدي المشروط (تكافل وكرامة) {الإدارة العامة للدعم النقدي} ## ◆ برنامج الدعم النقدي المشروط (تكافل وكرامة)… ( على الأقل طفل واحد ) من سن حديثي الولادة إلى سن ال 18 سنة، والأطفال بعد سن 6 سنوات تكون ملتحقة بالتعليم ومسجلة فى مدارس وتحضر أيام الدراسة`
- **RTL / Formatting Flags:**
  - Leading site breadcrumb boilerplate (`هذة الخدمة مقدمة من الوزارة… الرئيسية الخدمات الحماية الاجتماعية`) precedes the main heading.
  - Decorative glyphs/braces (`◆`, `{…}`) and spaced parentheses `( على الأقل طفل واحد )`.
- **Factual Claims to Verify Against Official Page:**
  - Program title and administering directorate (`الإدارة العامة للدعم النقدي`).
  - Child eligibility requirement: at least 1 child from newborn up to age `18`, with children older than age `6` enrolled in school and attending classes.

### Chunk 2
- **Pilot Chunk ID:** `63526b4788a5d45cb3d29f58a2ec5ee6b3f8e4d611f104222e4e8cbae0eb44e8`
- **Page Reference:** `null` (HTML single-page) | **Length:** `999` chars
- **Preview:** `بالأسرة ( على الأقل طفل واحد ) من سن حديثي الولادة إلى سن ال 18 سنة، والأطفال بعد سن 6 سنوات تكون ملتحقة بالتعليم ومسجلة فى مدارس وتحضر أيام الدراسة بانتظام بنسبة لا تقل عن 80% من إجمالى أيام المدرسة طول السنة ومن سن 18: 26 سنه يكونوا ملتحقين بالتعليم فوق المت… بالتعليم الخاص بمصروفات سنوية أكثر من 5 آلاف جنية في السنة للطفل الواحد للإبتدائى أو الإعدادى و 8 آلاف جنية للثانوى أو الجامعى. ه سفر أى من`
- **RTL / Formatting Flags:**
  - Numeric range `18: 26 سنه` — verify RTL colon direction and age-range ordering.
  - Inline Arabic lettered list marker `ه سفر أى من` flattened without a line break.
- **Factual Claims to Verify Against Official Page:**
  - Minimum school attendance threshold (`80%` of school days per year).
  - Youth age bracket `18–26` enrolled in above-intermediate/university education.
  - Private-school tuition exclusion thresholds (`5,000 EGP/year` primary/preparatory; `8,000 EGP/year` secondary/university per child) — verify whether still current.

### Chunk 3
- **Pilot Chunk ID:** `79a41a8566366f0ecf11cc6f41f36bbd7851fe2fa50dd3e4f98d99ed87854b6b`
- **Page Reference:** `null` (HTML single-page) | **Length:** `1,000` chars
- **Preview:** `يوجد أبناء بالتعليم الخاص بمصروفات سنوية أكثر من 5 آلاف جنية في السنة للطفل الواحد للإبتدائى أو الإعدادى و 8 آلاف جنية للثانوى أو الجامعى. ه سفر أى من الزوجين خارج البلاد للعمل لمدة سنة أو خلال فترة عامين سابقين لتاريخ تقديم تظلم إيقاف المساعدة أو عدم التواجد … يحصل على معاش شهرى تأميني أو معاش محول أو يعمل عمالة منتظمة بإشتراك تأمينى او عمالة منتظمة بدون إشتراك تأمينى ولا يكون صاحب مشروع او مهن حرة`
- **RTL / Formatting Flags:**
  - Inline Arabic lettered marker `ه` without list bullet/newline separation.
- **Factual Claims to Verify Against Official Page:**
  - Foreign travel/work exclusion window (`1 year` or within `2 years` prior to submitting an appeal against assistance suspension).
  - Exclusion rules for insured monthly pension, transferred pension, regular insured/uninsured employment, business ownership, or freelance professions.

### Chunk 4
- **Pilot Chunk ID:** `5e49b81cd41e481095ad571ae0e44b0d819ece21968582812456b320905d4df9`
- **Page Reference:** `null` (HTML single-page) | **Length:** `1,000` chars
- **Preview:** `كرامة يحصل على معاش شهرى تأميني أو معاش محول أو يعمل عمالة منتظمة بإشتراك تأمينى… على أن تساوى أو تزيد القيمة التقديرية لدخل الأسرة عن "1800 جنية" شهريا. و سفر صاحب كارت كرامة خارج البلاد للعمل ل… لب للمقيدين جامعيا. كود كشف الإعاقة من اللجان الطبية في حالة المرض المزمن والإعاقة. صورة شهادة وفاة الزوج / الزوجة للأرامل. صورة شهادة الهجر`
- **RTL / Formatting Flags:**
  - Quoted monetary amount `"1800 جنية"` — verify RTL quote placement and current currency threshold.
  - Inline Arabic lettered marker `و سفر صاحب كارت كرامة` flattened without a line break.
  - Ends mid-word (`…لب للمقيدين جامعيا`), preserved cleanly via overlap in Chunk 5.
- **Factual Claims to Verify Against Official Page:**
  - Karama estimated family income threshold (`>= 1,800 EGP/month`) — verify whether still current on MOSS's live policy.
  - Karama cardholder foreign travel/work exclusion rule.
  - Required supporting documents: disability medical commission code, widow/widower death certificate, abandonment/separation certificate.

### Chunk 5
- **Pilot Chunk ID:** `286549c4402e881c649adc9f7ee67d5be9a6c8599fc1dc2079cc6931afb099f8`
- **Page Reference:** `null` (HTML single-page) | **Length:** `258` chars
- **Preview:** `وقيد طالب للمقيدين جامعيا. كود كشف الإعاقة من اللجان الطبية في حالة المرض المزمن والإعاقة. صورة شهادة وفاة الزوج / الزوجة للأرامل. صورة شهادة الهجر أو ما يدل على الانفصال. صورة إقرار الوصاية للأيتام. صورة شهادة السجن لحالات سجن الأب أو الأم. قيد عائلى مميكن.`
- **RTL / Formatting Flags:**
  - Slash separator `الزوج / الزوجة` — confirm visual reading order.
  - Missing `publication_date` and `last_updated` across the entire page.
- **Factual Claims to Verify Against Official Page:**
  - Complete required document list: university enrollment certificate, medical commission disability code, spouse death certificate, abandonment/separation proof, orphan guardianship declaration, parent imprisonment certificate, automated family record (`قيد عائلى مميكن`).

---

## 4. Reviewer Identity & Attribution Limitation

- `POST /api/v1/documents/{doc_code}/reviews` is guarded by `require_admin()` ([main.py](file:///c:/Users/mosa/Desktop/HAQI2/HAQI/backend/main.py)), which checks a single shared `ADMIN_API_KEY` secret in the `X-Admin-Key` header.
- `reviewer_id` is supplied as a free-text field in the JSON request body (`SourceReviewRequest`).
- **Security limitation:** `reviewer_id` is an **unauthenticated audit label**, not a cryptographically or individually authenticated administrator identity, and **must not** be treated as non-repudiable attribution until individual admin authentication (e.g., OIDC/SSO or per-admin signed tokens) is introduced.

---

## 5. Persistent PostgreSQL Onboarding Procedure (Preparation Only — Not Yet Executed)

Do **not** execute against a production/persistent database until a human reviewer has inspected the official MOSS page and is ready to record an explicit decision:

1. **Ensure PostgreSQL migrations are at head (`9e2f4a7c8b10`):**
   - Run `alembic -c alembic.ini upgrade head` against the target PostgreSQL database and verify `GET /api/v1/ready` returns healthy.
2. **Register & activate the `moss` authority (enables controlled HTTPS fetching only — does NOT verify documents):**
   - `POST /api/v1/authorities` (with `X-Admin-Key`) using `authority_id: "moss"`, `name: "Ministry of Social Solidarity"`, `official_domains: ["moss.gov.eg"]`, `official_portal_url: "https://www.moss.gov.eg/"`, `category: "social_protection"`, `verification_evidence_urls: [<official Takaful & Karama URL>]`, `status: "active"`.
3. **Register the candidate document (remains `pending_review`):**
   - `POST /api/v1/documents` (with `X-Admin-Key`) with `doc_code` (e.g. `MOSS-TAKAFUL-KARAMA-1`), `authority_id: "moss"`, `title`, `authority: "Ministry of Social Solidarity"`, `original_url: <canonical MOSS URL>`, `document_type: "html"`, `service_category: "social_protection"`, `version: "unreported"`.
   - Confirm response reports `verification_status: "pending_review"`.
4. **Secure re-fetch & ingestion:**
   - `POST /api/v1/documents/{doc_code}/ingest` (with `X-Admin-Key`).
   - Runs strict HTTPS/TLS, DNS public-unicast IP check, intra-domain redirect validation, 25 MiB limit, and HTML extraction.
5. **Verify dual fingerprints & audit snapshot:**
   - Record the returned `raw_response_sha256` (raw HTTP response audit hash) and `extracted_content_sha256` (review-bound normalized text hash), plus `chunks_inserted` and `extraction_quality`.
   - Confirm `document_content_versions` contains the immutable snapshot and `official_documents.verification_status` is still `pending_review`.
6. **Human review & explicit audit event:**
   - Human reviewer compares extracted chunks against the live official MOSS page (checking RTL formatting, monetary thresholds, and required documents).
   - Submit `POST /api/v1/documents/{doc_code}/reviews` (with `X-Admin-Key`) containing `verification_status` (`verified`, `rejected`, or `outdated`), `reviewer_id`, `review_evidence_url` (must match `moss.gov.eg`), and concise `review_notes` referencing the reviewed `extracted_content_sha256`.
   - Confirm an append-only row is written to `source_review_events` with `reviewed_source_fingerprint` and `reviewed_content_sha256 == extracted_content_sha256`.
7. **Verified-only retrieval validation:**
   - Before review: confirm `HybridRetrievalService` and `search_semantic_chunks()` return **0** chunks for `doc_code`.
   - After `verified` review (and embedding generation once a production embedding model is selected): confirm only current chunks matching `extracted_content_sha256` are eligible; confirm `rejected`, `outdated`, or modified content is immediately excluded.
