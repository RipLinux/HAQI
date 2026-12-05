# 07 — مرجع واجهات الـ Backend API ولوحة الإدارة (Backend API & Admin Reference)

المرجع المصدري: `backend/main.py` (`27` نقطة نهاية مُنفّذة فعلياً) و `backend/app/rag_schemas.py`.  
الوثائق التفاعلية أثناء التشغيل المحلي: `http://127.0.0.1:8000/docs`.

> **تنبيه أمني:** جميع القيم في الأمثلة أدناه بيانات توضيحية وهمية (Fake Illustrative Data). لا يُسمح بتضمين أي مفتاح `ADMIN_API_KEY` حقيقي في التوثيق.

---

## 1. آليات المصادقة والأمان المطبّقة

| الآلية | الوصف | الملف المرجعي |
|---|---|---|
| **الهوية المجهولة (Anonymous Cookie)** | يُصدر الخادم كوكي `HttpOnly` (`haqi_anonymous`) عند أول محادثة لربط الجلسات دون جمع بيانات شخصية، مع فحص `Origin` عبر `require_same_origin`. | `backend/app/security/anonymous.py` |
| **حماية مسارات الإدارة (`require_admin`)** | تتطلب ترويسة `X-Admin-Key` مطابقة لمتغير البيئة `ADMIN_API_KEY` (مقارنة آمنة بـ `secrets.compare_digest`). ترجع `503` إذا لم يُضبط المفتاح و `401` إذا كان خاطئاً. | `backend/main.py` (`L62-L68`) |

---

## 2. الفهرس الكامل لجميع نقاط النهاية (All 27 Implemented Endpoints)

### أ. الصحة والجاهزية (Health & Readiness)
| Method | Path | Auth | الوصف |
|---|---|---|---|
| `GET` | `/` | عام | فحص أساسي للتوافق الخلفي (`status`, `version`, `database_engine`). |
| `GET` | `/api/v1/health` | عام | حالة النظام + عدد الوثائق المسجلة والمقاطع المفهرسة. |
| `GET` | `/api/v1/ready` | عام | يتحقق من اتصال قاعدة البيانات ووجود الجداول الـ 14 والوصول إلى Alembic head `9e2f4a7c8b10`. |

### ب. محادثة المواطن والجلسات (Citizen Chat, Sessions & Identity)
| Method | Path | Auth | الوصف |
|---|---|---|---|
| `POST` | `/api/v1/chat` | Same-Origin + Cookie | المسار الرئيسي لـ RAG (NLP → Retrieval → Validation → Local LLM → Citations/Abstention). |
| `POST` | `/api/v1/sessions` | Same-Origin + Cookie | إنشاء أو استرجاع جلسة محادثة للمستخدم المجهول. |
| `GET` | `/api/v1/sessions/{session_id}` | Cookie | استرجاع سجل رسائل جلسة مملوكة لنفس المستخدم (`404` لغير المالك). |
| `DELETE` | `/api/v1/sessions/{session_id}` | Same-Origin + Cookie | حذف سجل المحادثة التزاماً بضوابط الخصوصية وتقليل البيانات. |
| `POST` | `/api/v1/identity/rotate` | Same-Origin + Cookie | تدوير رمز الهوية المجهولة (`401` إن لم توجد هوية). |
| `POST` | `/api/v1/identity/logout` | Same-Origin + Cookie | إبطال الكوكي ومسح الهوية المجهولة. |
| `POST` | `/api/v1/feedback` | Same-Origin + Cookie | حفظ تقييم المستخدم (`rating` 1–5، `is_helpful`, `comment`). |

### ج. مستكشف الخدمات والأهلية (Government Services Navigator)
| Method | Path | Auth | الوصف |
|---|---|---|---|
| `GET` | `/api/v1/services` | عام | عرض الإجراءات الحكومية المهيكلة (مع تصفية اختيارية `?category=`). |
| `GET` | `/api/v1/services/{service_slug}` | عام | تفاصيل خدمة محددة (`?sub_type=first_time\|renewal\|replacement\|general`). |
| `POST` | `/api/v1/services/{service_slug}/check-eligibility` | عام | فحص تفاعلي للأهلية والمستندات الناقصة وإرجاع `readiness_percentage`. |

### د. سجل الجهات والمصادر والاستيعاب والمراجعة (Knowledge Base & Review)
| Method | Path | Auth | الوصف |
|---|---|---|---|
| `GET` | `/api/v1/authorities` | عام | قائمة الجهات الحكومية المسجلة ونطاقاتها الرسمية وحالتها. |
| `POST` | `/api/v1/authorities` | **Admin (`X-Admin-Key`)** | تسجيل أو تحديث جهة حكومية (`CreateAuthorityRequest`). |
| `GET` | `/api/v1/documents` | عام | قائمة الوثائق المسجلة وحالة مراجعتها وبصماتها (`?category=`). |
| `POST` | `/api/v1/documents` | **Admin (`X-Admin-Key`)** | تسجيل وثيقة جديدة (تبدأ دائماً بـ `pending_review`). |
| `POST` | `/api/v1/documents/{doc_code}/ingest` | **Admin (`X-Admin-Key`)** | جلب HTTPS آمن للوثيقة واستخراج نصها وتقطيعها وحفظ البصمات المزدوجة (`502` عند فشل الجلب). |
| `GET` | `/api/v1/documents/{doc_code}/review-package` | **Admin (`X-Admin-Key`)** | حزمة المراجعة الكاملة (بيانات الوثيقة + المقاطع الحالية + سجل المراجعات). |
| `POST` | `/api/v1/documents/{doc_code}/reviews` | **Admin (`X-Admin-Key`)** | تسجيل قرار مراجعة (`verified`/`rejected`/`outdated`) مع `expected_content_sha256` (`409` عند تغيّر المحتوى). |

### هـ. إدارة النموذج اللغوي والتقييم والتعارضات (Admin LLM, Validation & Evaluation)
| Method | Path | Auth | الوصف |
|---|---|---|---|
| `GET` | `/api/v1/admin/llm/status` | **Admin (`X-Admin-Key`)** | إرجاع إعدادات LLM المنقّاة (`mode`, `provider_id`, `model_id`, `base_url`, `api_key_configured`, `privacy_note`) دون كشف أي أسرار. |
| `POST` | `/api/v1/admin/llm/test-connection` | **Admin (`X-Admin-Key`)** | اختبار الاتصال الحي بـ `/models` والتحقق من توفر النموذج المحدد وقياس الزمن (`latency_ms`). |
| `POST` | `/api/v1/validate` | **Admin (`X-Admin-Key`)** | فحص مستقل لجودة الدليل وإجابة مقترحة (`StandaloneValidationRequest`). |
| `GET` | `/api/v1/contradictions` | **Admin (`X-Admin-Key`)** | استعراض أعلام تعارض المصادر. |
| `POST` | `/api/v1/contradictions/{flag_id}/resolve` | **Admin (`X-Admin-Key`)** | حل تعارض مصدر مع تحديد الوثيقة المفضلة. |
| `POST` | `/api/v1/evaluation/run` | **Admin (`X-Admin-Key`)** | تشغيل التقييم المعياري وحفظ النتائج. |
| `GET` | `/api/v1/evaluation/report` | **Admin (`X-Admin-Key`)** | استرجاع آخر تقرير تقييم معياري. |

---

## 3. أمثلة طلبات واستجابات رئيسية (Illustrative Examples)

### مثال 1: `POST /api/v1/chat`
**الطلب:**
```json
{
  "question": "ما هي نسبة حضور الأطفال في المدارس المطلوبة؟",
  "session_id": "sess_demo_001",
  "service_category": null
}
```
**الاستجابة (`200 OK`):**
```json
{
  "status": "success",
  "session_id": "sess_demo_001",
  "decision_type": "answered",
  "answer": "يجب أن تحضر الأطفال أيام الدراسة بانتظام بنسبة لا تقل عن 80% من إجمالي أيام المدرسة [E1].",
  "citations": [
    {
      "doc_code": "PILOT-MOSS-1",
      "title": "برنامج الدعم النقدي المشروط تكافل وكرامة",
      "authority": "Ministry of Social Solidarity",
      "original_url": "https://www.moss.gov.eg/...",
      "verification_status": "verified",
      "evidence_id": "E1",
      "page_number": null
    }
  ],
  "generation": {
    "status": "generated",
    "provider_id": "ollama",
    "model_id": "qwen3.5:2b-q4_K_M",
    "error_code": null
  }
}
```

### مثال 2: `POST /api/v1/admin/llm/test-connection`
**الترويسات:** `X-Admin-Key: <LOCAL_ADMIN_KEY_PLACEHOLDER>`  
**الاستجابة (`200 OK`):**
```json
{
  "mode": "local",
  "reachable": true,
  "model_available": true,
  "available_models_count": 4,
  "latency_ms": 176.9,
  "error_code": null,
  "message": "Connected; model 'qwen3.5:2b-q4_K_M' is available."
}
```

### مثال 3: `POST /api/v1/documents/{doc_code}/reviews`
**الطلب:**
```json
{
  "verification_status": "verified",
  "reviewer_id": "reviewer-example",
  "review_evidence_url": "https://www.moss.gov.eg/example-official-page",
  "review_notes": "Checked extracted Arabic text against official page.",
  "expected_content_sha256": "0000000000000000000000000000000000000000000000000000000000000000"
}
```
**أهم رموز الخطأ:** `400` (سؤال فارغ)، `401` (مفتاح إدارة غير صالح)، `404` (وثيقة أو جلسة غير موجودة)، `409` (تغيّر `extracted_content_sha256` منذ فتح حزمة المراجعة)، `422` (رابط خارج النطاق الرسمي أو حقول مراجعة ناقصة)، `502` (فشل جلب المصدر الرسمي)، `503` (`ADMIN_API_KEY` غير مُعيّن).
