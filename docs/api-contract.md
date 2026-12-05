# HAQI API Contract — للواجهة (هبة)

- **Base URL (محليًا):** `http://localhost:8000`
- **Swagger:** `http://localhost:8000/docs` — **OpenAPI JSON:** `http://localhost:8000/openapi.json`
  (تقدري تولّدي TypeScript Types منه: `npx openapi-typescript http://localhost:8000/openapi.json -o src/types/api.ts`)
- **CORS:** يعتمد على `CORS_ORIGINS`، وقائمة الأصول صريحة لأن الطلبات تستخدم cookies؛ لا تستخدم `*`.
- **هوية المواطن:** ينشئ الخادم هوية مجهولة داخل cookie من نوع HttpOnly. لا ترسلي أو تخزني token الهوية في JavaScript.
- **الطلبات المغيّرة للبيانات:** أرسلي `Origin` من أصل مسموح؛ الطلبات التي لا تحتوي Origin موثوقًا تُرفض بـ 403.
- **الأخطاء:** `{"detail": "..."}` مع كود 400 (سؤال فاضي)، أو 403 (Origin غير مسموح)، أو 404 (مورد غير موجود أو غير مملوك للهوية)، أو 422 (Request غلط).
- كل الأمثلة تحت **توضيحية للشكل** والنصوص الحقيقية بتيجي من الـ Backend.

> ⚠️ أسماء الـ endpoints والـ status هنا هي **الحالية في الكود**. لو الفريق اتفق على أسماء تانية (مثلًا `/chat/ask`) هنحدّث الملف ده ونبلّغك.

## الـ Endpoints

| # | Method | Path | الاستخدام في الواجهة |
|---|---|---|---|
| 1 | GET | `/api/v1/health` | فحص إن الـ Backend شغال |
| 2 | POST | `/api/v1/chat` | **المساعد الذكي** |
| 3 | POST | `/api/v1/sessions` | إنشاء/استرجاع جلسة |
| 4 | GET | `/api/v1/sessions/{session_id}` | سجل المحادثة |
| 5 | DELETE | `/api/v1/sessions/{session_id}` | حذف المحادثة (الخصوصية) |
| 6 | GET | `/api/v1/services?category=` | **عرض الخدمات** |
| 7 | GET | `/api/v1/services/{service_slug}?sub_type=` | **تفاصيل خدمة** |
| 8 | POST | `/api/v1/services/{service_slug}/check-eligibility` | **فحص المستندات والأهلية** |
| 9 | GET | `/api/v1/documents?category=` | المصادر الرسمية |
| 10 | POST | `/api/v1/feedback` | تقييم المستخدم للإجابة |
| 11 | GET | `/api/v1/authorities` | الجهات المسجلة |
| 12 | POST | `/api/v1/authorities` | تسجيل جهة (إدارة) |
| 13 | POST | `/api/v1/documents/{doc_code}/ingest` | جلب مصدر مسجل (إدارة) |

(الباقي — `validate`, `contradictions`, `evaluation/*`, `POST /documents` — للإدارة والتقييم، مش للمواطن.)

تسجيل الجهات والوثائق وبدء ingestion يتطلب `X-Admin-Key`. تسجيل جهة لا
يعني توثيق مستنداتها؛ الجهات الجديدة غير نشطة افتراضيًا، وكل مستند يبدأ
بحالة `pending_review`. مسار ingestion لا يقبل URL من المستخدم؛ يستخدم
الرابط المسجل ويتحقق من قائمة النطاقات وعمليات التحويل قبل الجلب.

---

## 2) POST `/api/v1/chat`

**Request**
```json
{
  "question": "عايز أعرف الأوراق المطلوبة عشان أطلع بطاقة رقم قومي",
  "session_id": null,
  "service_category": null
}
```
- `question` إجباري. الباقي اختياري.
- `user_id` لا يُستخدم لتحديد المالك في الـ API العام؛ المالك دائمًا هو الهوية الموجودة في cookie.
- **المحادثة متعددة الأدوار:** خدي `session_id` من الـ response وابعتيه في الرسالة اللي بعدها.
  لو الرد كان `clarification_needed` والمستخدم اختار (مثلًا "تجديد")، ابعتي اختياره كـ `question` جديد بنفس الـ `session_id`.
- استخدمي `credentials: "include"` في `fetch` لإرسال cookie واستقبالها. المتصفح يدير cookie وهي غير متاحة لـ JavaScript.

**Response** (الشكل)
```json
{
  "status": "success",
  "session_id": "…",
  "user_id": "guest_user",
  "received_question": "…",
  "decision_type": "answered",
  "answer": "نص الإجابة بالعربي",
  "structured_guidance": {
    "specific_service": "…",
    "procedural_steps": ["…", "…"],
    "required_documents": ["…"],
    "responsible_authority": "…",
    "fees_and_duration": "…",
    "reference_and_verification": "…",
    "methodological_note": "…"
  },
  "clarification_question": null,
  "clarification_options": [],
  "sources": ["…"],
  "citations": [
    {
      "doc_code": "…", "title": "…", "authority": "…",
      "original_url": "https://…", "last_updated": "…",
      "verification_date": null, "reviewed_at": "...", "version": "1.0",
      "verification_status": "verified",
      "reviewer_id": "...", "review_evidence_url": "https://...",
      "relevance_score": 0.87, "document_id": "…", "chunk_id": "…",
      "page_number": 2, "supporting_passage": "…", "evidence_id": "E1"
    }
  ],
  "generation": {
    "status": "generated",
    "provider_id": "openai",
    "model_id": "explicitly-configured-model",
    "model_version": "provider-reported-version",
    "error_code": null
  },
  "nlp_analysis": { "…": "للتصحيح فقط، مش لازم تعرضيه" },
  "evidence_validation": { "is_sufficient": true, "decision_path": "path_1_verified_context", "…": "…" },
  "metrics": {}
}
```

### قواعد العرض حسب `decision_type`
| القيمة | تعرضي إيه |
|---|---|
| `answered` | `answer` + `structured_guidance` (خطوات، مستندات، جهة، رسوم) + `citations` كبطاقات مصادر |
| `clarification_needed` | `clarification_question` + أزرار من `clarification_options` |
| `safe_abstention` | `answer` (رسالة الامتناع) بتصميم مختلف + بدون خطوات. وما تعرضيش مصادر لو `citations` فاضية |

- `structured_guidance` و`citations` ممكن يبقوا فاضيين/`null` → اتعاملي معاهم كاختياريين.
- `evidence_validation.abstention_reason` ممكن يتعرض كسبب الامتناع.
- `generation.status` ممكن يكون `not_attempted`, `disabled`, `generated`,
  `rejected`, أو `failed`. لا تعرضي `error_code` كمعلومات تقنية للمستخدم.
- لا يُرجع النظام citation إلا لمقطع مسترجع من مصدر نشط وموثّق. بيانات
  `document_id`, `chunk_id`, `page_number`, و`supporting_passage` تحافظ على
  إمكانية تتبّع المرجع للمصدر والصفحة.

تفعيل التوليد اختياري ويتطلب إعدادًا صريحًا لـ `HAQI_LLM_PROVIDER`,
`HAQI_LLM_MODEL`, و`OPENAI_API_KEY` في بيئة التشغيل. الوضع الافتراضي لا
يستدعي LLM ويستخدم الرد المحدد أو الامتناع الآمن.

---

## 6) GET `/api/v1/services?category=`
```json
{
  "status": "success",
  "count": 8,
  "services": [
    {
      "chunk_id": "…", "service_slug": "national-id",
      "service_name_ar": "…", "sub_type": "first_time",
      "service_category": "…", "authority": "…",
      "steps": ["…"], "required_documents": ["…"],
      "eligibility_criteria": ["…"], "fees_text": "…",
      "processing_time": "…", "source_url": "https://…",
      "last_updated": "…", "verification_date": null,
      "reviewed_at": null, "verification_status": "pending_review",
      "is_official_verified": false
    }
  ]
}
```
كل عنصر = إجراء واحد (خدمة + نوع فرعي). لو عايزة تجمّعي حسب الخدمة استخدمي `service_slug`.

الـ slugs الموجودة حاليًا: `national-id`, `birth-certificate`, `family-record`, `notary-power-of-attorney`, `takaful-and-karama`, `egyptian-passport`.
القيم الممكنة لـ `sub_type`: `first_time | renewal | replacement | general`.

## 7) GET `/api/v1/services/{service_slug}?sub_type=`
```json
{ "status": "success", "service_slug": "national-id", "procedures": [ { "…": "نفس حقول عنصر الخدمات + doc_code و doc_title و version" } ] }
```
404 لو الـ slug مش موجود.

## 8) POST `/api/v1/services/{service_slug}/check-eligibility`  ← واجهة فحص المستندات
**Request**
```json
{ "sub_type": "first_time", "age": 20, "available_documents": ["شهادة ميلاد", "صورة شخصية"] }
```
**Response**
```json
{
  "service_slug": "national-id", "service_name_ar": "…", "sub_type": "first_time",
  "is_eligible": true,
  "eligibility_notes": ["…"],
  "required_documents": ["…"],
  "matched_documents": ["…"],
  "missing_documents": ["…"],
  "readiness_percentage": 66.7,
  "official_reference": { "doc_code": "…", "title": "…", "authority": "…", "original_url": "…", "last_updated": "…", "verification_date": null, "reviewed_at": null, "version": "1.0", "verification_status": "pending_review", "reviewer_id": null, "review_evidence_url": null, "relevance_score": 1.0 }
}
```
اعرضي `missing_documents` كقائمة "ناقص" و`readiness_percentage` كشريط تقدم.
المطابقة الحالية بالكلمات (مش ذكاء اصطناعي) فممكن تتجاهل صياغات مختلفة. الأفضل تخلي المستخدم يختار من `required_documents` بدل ما يكتب حر.

## 3–5) الجلسات
- `POST /api/v1/sessions` ينشئ محادثة جديدة للهوية الحالية ويعيد `{"status":"success","session":{…}}` مع `session_id`.
- `GET /api/v1/sessions/{id}` ← `{"status":"success","session":{"session_id":"…","messages":[…]}}`
- `DELETE /api/v1/sessions/{id}` ← `{"status":"deleted","session_id":"…","message":"…"}`
- لا ترسلي `user_id` أو `session_id` كإثبات هوية. كل عمليات القراءة أو التعديل تتحقق من ملكية المحادثة المرتبطة بالـ cookie؛ المحادثة غير الموجودة أو المملوكة لهوية أخرى تعيد 404 بنفس الشكل.
- الحذف وعمليات POST تتطلب Origin مطابقًا لقائمة `CORS_ORIGINS`. جلب السجل GET يتطلب cookie صالحًا، لكنه لا يغيّر بيانات المحادثة.

## الهوية المجهولة وCSRF
- اسم cookie الافتراضي `haqi_anonymous`؛ خصائصها `HttpOnly`, `SameSite=Lax`, ومدة افتراضية 30 يومًا.
- في `ENVIRONMENT=production` يجب أن تكون cookie `Secure`، ويرفض الإعداد بدء التشغيل إذا كانت `ANONYMOUS_COOKIE_SECURE=false`.
- `POST /api/v1/identity/rotate` يبدل token ويلغي صلاحية token السابق. `POST /api/v1/identity/logout` يلغي الهوية ويمسح cookie.
- `CORS_ORIGINS` قائمة مفصولة بفواصل من origins كاملة مثل `https://app.example`، ولا تقبل `*`. أرسلي Origin مسموحًا لطلبات chat وإنشاء/حذف المحادثات والتقييم وتدوير/إنهاء الهوية.

## 10) POST `/api/v1/feedback`
```json
{ "session_id": "…", "message_id": null, "rating": 4, "is_helpful": true, "comment": null }
```
`rating` من 1 إلى 5.

## 9) GET `/api/v1/documents?category=`
قائمة مصادر: `doc_code, title, authority, original_url, publication_date, last_updated, service_category, verification_date, reviewed_at, verification_status, reviewer_id, review_evidence_url, review_notes, version, is_official_verified, status`.

`verification_status` is one of `verified`, `pending_review`, `rejected`, or
`outdated`. `is_official_verified` is true only when a current human review
record includes a reviewer, review evidence, and notes for the current source
metadata. The deprecated `verification_date` field remains null; `reviewed_at`
is the timestamp of the review action, not a source publication or government
approval date. Adding a document always creates it as pending.

### POST `/api/v1/documents/{doc_code}/reviews`
Admin-protected. Records an append-only review event for a registered source.

```json
{
  "verification_status": "verified",
  "reviewer_id": "reviewer-id",
  "review_evidence_url": "https://official.example/source",
  "review_notes": "Evidence and authority were checked."
}
```

`reviewer_id` and `review_notes` are required for every decision;
`review_evidence_url` is required for `verified`. `reviewed_at` is set by the
server at submission time. Changes to the registered title, authority, URL,
publication/update dates, service category, or version invalidate the previous
decision and return effective status to `pending_review`.

---
### مش موجود حاليًا (قولي لو محتاجاه)
- رفع ملف مستند من المواطن (Document Upload) — الـ endpoint الحالي بيفحص قائمة أسماء مستندات مش ملفات.
- حسابات مسجلة؛ الهوية الحالية مجهولة ومبنية على cookie، ولا تدعم استعادة الهوية على جهاز آخر.
