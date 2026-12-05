# 05 — المصادر الحكومية الرسمية ومسار الاستيعاب والتدقيق (Official Sources & Document Ingestion)

المراجع المصدرية: `backend/app/source_registry.py`, `backend/app/source_provenance.py`, `backend/app/modules/ingestion/secure_fetcher.py`, `backend/app/modules/ingestion/ingestor.py`, `backend/app/database.py`.

> **ملاحظة حاسمة:** ميزة **البحث الرسمي على الويب الحكومي (Official Government Web Search)** **غير مُنفّذة حالياً (Planned / Not Implemented)**. النظام حالياً لا يجلب سوى الروابط المُسجّلة مسبقاً لجهات حكومية نشطة ومُعتمدة عبر خط الاستيعاب الصريح.

---

## 1. مسار الاستيعاب الكامل خطوة بخطوة (End-to-End Ingestion Pipeline)

```mermaid
flowchart TD
    S1["1. Authority Registration\ngovernment_authorities (status=active)"] --> S2["2. Official Domain Validation\nvalidate_official_url() HTTPS + DNS Label"]
    S2 --> S3["3. Document Registration\nofficial_documents (verification_status=pending_review)"]
    S3 --> S4["4. Secure Fetch\ndownload_registered_source() SSRF & Redirect Guard"]
    S4 --> S5["5. Extraction & Cleaning\nHTML/PDF Extractor + clean_arabic_text()"]
    S5 --> S6["6. Dual Content Fingerprinting\nraw_response_sha256 + extracted_content_sha256"]
    S6 --> S7["7. Deterministic Chunking & Intent Inference\nchunk_size=1000, overlap=150, _infer_document_intent()"]
    S7 --> S8["8. Optional E5 Embedding & Indexing\ndocument_embeddings (pgvector)"]
    S8 --> S9["9. Review Audit Event\nPOST /api/v1/documents/{doc_code}/reviews"]
    S9 -->|"verified & matching SHA-256"| S10["10. Verified-Only Retrieval Eligibility"]
```

---

## 2. ضوابط الأمان وموثوقية الجلب (Security & Provenance Controls)

1. **التحقق من النطاق الرسمي (`backend/app/source_registry.py`):**
   - `normalize_official_domain()`: يرفض Wildcards (`*`) وعناوين IP المباشرة وأي سلاسل غير DNS.
   - `host_matches_official_domains()`: يطابق بالحدود الدقيقة لتسميات DNS (`host == domain` أو `host.endswith("." + domain)`). يرفض تلقائياً النطاقات الخادعة مثل `moss.gov.eg.attacker.example`.
   - `validate_official_url()`: يُلزم `https://` فقط على المنفذ `443` بدون بيانات اعتماد أو `#fragment`.
2. **الجلب الآمن وحماية SSRF (`backend/app/modules/ingestion/secure_fetcher.py`):**
   - `download_registered_source()` يتحقق من أن الجهة نشطة وأن الرابط مطابق للـ allowlist، ثم يفحص عبر `_resolve_public_addresses()` أن جميع عناوين IP المُعادة هي **عناوين عامة (Public Unicast)** (يرفض `127.0.0.0/8`, `10.0.0.0/8`, `169.254.169.254`, `::1`).
   - يتحقق من كل إعادة توجيه (Redirect) لضمان بقائها داخل نفس النطاق الحكومي الرسمي وبحجم أقصى `25 MiB` (`MAX_INGESTION_FILE_BYTES`).
3. **البصمتان المزدوجتان (`backend/app/source_provenance.py`):**
   - `raw_response_sha256`: بصمة بايتات استجابة HTTP الخام (تتغير عند وجود رموز ASP.NET/CSRF ديناميكية في صفحات مثل `moss.gov.eg`).
   - `extracted_content_sha256`: بصمة النص المستخرج بعد التطبيع المحافظ — تبقى ثابتة ما لم يتغير النص العربي أو الأرقام أو الرسوم الفعلية، وترتبط بها قرارات المراجعة ومعرّفات المقاطع (`chunk_id`).
4. **إبطال المراجعة تلقائياً (Stale Review Invalidation):**
   - في `DatabaseManager._apply_source_verification()` و `HybridRetrievalService._is_verified_active_source()`: أي تعديل في بيانات الوثيقة (`metadata_fingerprint`) أو في النص المستخرج (`extracted_content_sha256`) يُعيد الحالة فوراً إلى `pending_review` ويستبعد الوثيقة من الاسترجاع حتى يُسجَّل حدث مراجعة جديد.

---

## 3. المراجعة المبدئية بمساعدة الذكاء الاصطناعي مقابل المراجعة البشرية النهائية

- **المراجعة المبدئية (Provisional AI-Assisted Review):** استُخدمت حصراً بتفويض صريح من المستخدم في قواعد القبول المحلية عبر `POST /api/v1/documents/{doc_code}/reviews` بهوية مراجع آلي واضحة (`reviewer_id="ai-provisional-review-antigravity"`) وبملاحظة صريحة إلزامية تنص على أنها للاختبار المحلي فقط وليست اعتماداً بشرياً أو مؤسسياً نهائياً.
- **المراجعة البشرية النهائية (Final Human Review):** لا تزال **معلّقة (PENDING)**؛ يجب أن يراجع شخص مختص كل مقطع مقابل الصفحة الرسمية الحية ويسجل قراره (وبعد تطبيق المصادقة الفردية للمشرفين في الإنتاج).

---

## 4. نتائج التدقيق الحي الشامل لجميع المصادر الـ 12 في المشروع

تم فحص جميع المصادر الـ 12 الفريدة عبر قواعد البيانات الأربع باستخدام `download_registered_source` الفعلي (مُوثَّق في `docs/DEVICE_B_ACCEPTANCE_REPORT.md`):

| رمز الوثيقة (`doc_code`) | الجهة / النطاق | نتيجة الجلب والاستخراج الحي | التصنيف التدقيقي | الاعتماد المبدئي | الإجراء المطلوب |
|---|---|---|---|---|---|
| `PILOT-MOSS-1` | وزارة التضامن (`moss.gov.eg`) | `50,851` بايت، `3,255` حرف عربي، `5` مقاطع (`f3059618...`) | `VERIFIED_OFFICIAL_SOURCE` | **نعم** (في القواعد الـ 4) | مراجعة بشرية نهائية |
| `MOI-PASSPORT-2025-V2` | وزارة الداخلية (`moi.gov.eg`) | `11,192` بايت، `1,241` حرف عربي، `2` مقطع (`69030007...`) | `VERIFIED_OFFICIAL_SOURCE` | **نعم** (في القواعد الـ 4) | مراجعة بشرية نهائية |
| `MOSS-PENSION-2025-V2` | وزارة التضامن (`moss.gov.eg`) | نفس الصفحة النهائية لـ `PILOT-MOSS-1` | `DUPLICATE_SOURCE` | لا (معلّق) | عدم تكرار الاعتماد / توحيد المرجع |
| `CSO-NID-2025-V3` | الأحوال المدنية (`publicservices.moi.gov.eg`) | يُعيد التوجيه إلى صفحة تسجيل دخول Keycloak OAuth | `INVALID_OR_REDIRECTED_SOURCE` | لا (معلّق) | توفير صفحة إرشادية عامة بدون تسجيل دخول |
| `CSO-CERT-2025-V2` | الأحوال المدنية (`moi.gov.eg/home/directoryservices`) | `881` حرفاً عربياً — قائمة أسماء خدمات فقط بدون خطوات | `CONTENT_EXTRACTION_FAILED` / `NEEDS_HUMAN_REVIEW` | لا (معلّق) | استبدال بروابط الصفحات التفصيلية لكل وثيقة |
| `MOJ-NOTARY-2025-V1` | الشهر العقاري (`khadamatmisr.gov.eg/node/37`) | `264` حرفاً عربياً — روابط ترويسة وتذييل فقط | `CONTENT_EXTRACTION_FAILED` | لا (معلّق) | استبدال بمصدر رسمي يحتوي خطوات التوكيلات |
| `MOL-EMPLOYMENT-CERTIFICATE-2026` | الاتصالات/العمل (`mcit.gov.eg`) | فشل الجلب الحي عبر `secure_fetcher` | `OFFICIAL_SOURCE_BUT_FETCH_FAILED` | لا (معلّق) | التحقق من إتاحة الرابط أو توفير PDF رسمي |
| `NOSI-INSURANCE-NUMBER-LOOKUP` | التأمينات (`nosi.gov.eg`) | قالب Angular/SharePoint (`{{resources.Get(...)}}`) | `CONTENT_EXTRACTION_FAILED` | لا (معلّق) | يحتاج استخراج SPA أو PDF رسمي معتمد |
| `NOSI-INSURANCE-NUMBER-REGISTRATION` | التأمينات (`nosi.gov.eg`) | رابط يحتوي حروفاً عربية غير مُرمّزة Percent-Encoding | `OFFICIAL_SOURCE_BUT_FETCH_FAILED` | لا (معلّق) | ترميز الرابط + معالجة قالب SharePoint |
| `NOSI-INSURANCE-PERIODS` | التأمينات (`nosi.gov.eg`) | `146` حرفاً عربياً — هيكل صفحة فارغ | `CONTENT_EXTRACTION_FAILED` | لا (معلّق) | توفير مصدر نصي/PDF رسمي |
| `NOSI-PENSION-PAYMENT-CHANNEL` | التأمينات (`nosi.gov.eg`) | قالب Angular/SharePoint (`{{resources.Get(...)}}`) | `CONTENT_EXTRACTION_FAILED` | لا (معلّق) | توفير مصدر نصي/PDF رسمي |
| `NOSI-PENSION-PAYMENT-LOOKUP` | التأمينات (`nosi.gov.eg`) | `39` حرفاً عربياً — صفحة أخبار فارغة | `CONTENT_EXTRACTION_FAILED` | لا (معلّق) | توفير مصدر نصي/PDF رسمي |
