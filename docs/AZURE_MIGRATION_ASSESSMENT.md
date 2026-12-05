# HAQI — Azure Migration Feasibility & Cost Assessment (NO DEPLOYMENT)

> **تاريخ التقييم:** 2026-12-05 | **الحالة:** دراسة جدوى ومعمارية فقط — **لم يتم إنشاء أو نشر أي موارد Azure أو تعديل أي اشتراك**

يقيّم هذا المستند جاهزية مشروع **HAQI (حقي)** للانتقال إلى **Microsoft Azure**، ويقارن بصراحة بين **خيار ترحيل النموذج فقط (Model-Only Cloud Migration)** و**خيار الترحيل الكامل للتطبيق (Full HAQI Cloud Migration)**، مع تقديرات تكلفة شهرية واضحة لأحمال العرض (Demo) والمنخفضة (Low) والمتوسطة (Medium).

---

## 1. المعمارية المقترحة على Azure (Architecture Diagram)

```mermaid
flowchart TD
    Citizen["المواطن (متصفح عربي RTL)"] --> SWA["Azure Static Web Apps (React + Vite)"]
    SWA -->|HTTPS /api/v1| ACA["Azure Container Apps (FastAPI + Hybrid RAG + Official Web Search)"]
    ACA --> KV["Azure Key Vault (Secrets & Admin Auth Keys)"]
    ACA --> PG["Azure Database for PostgreSQL Flexible Server (pgvector + 14 Tables)"]
    ACA --> BLOB["Azure Blob Storage (Official PDF/HTML Snapshots & SHA256 Archive)"]
    ACA --> AI["Microsoft Foundry (Serverless Qwen / Arabic Model Endpoint)"]
    ACA --> MON["Azure Monitor & Application Insights (Logs, Latency, Abstention Metrics)"]
    ACA -.->|جلب مقيّد HTTPS| GOV["المواقع الحكومية الرسمية (.gov.eg فقط)"]
    DEV["بيئة التطوير المحلية"] -.->|Fallback محلي مجاني| OLLAMA["Local Ollama (qwen3.5:2b-q4_K_M)"]
```

---

## 2. تقييم المكونات الثمانية (Component-by-Component Evaluation)

| المكون الحالي في HAQI | الخدمة المقترحة على Azure | تقييم الجاهزية | ملاحظات تقنية |
| --- | --- | --- | --- |
| **React + TypeScript + Vite (`frontend/`)** | **Azure Static Web Apps** | **جاهز مباشرة** | ملفات ثابتة (`dist/`)، دعم HTTPS وشهادات مجانية وتوجيه SPA (`/assistant`, `/review`) |
| **FastAPI (`backend/main.py`)** | **Azure Container Apps (Consumption)** | **جاهز مع Dockerfile** | يدعم التحجيم التلقائي (`scale-to-zero` للعرض أو `minReplicas=1` لتجنب Cold Start لنموذج E5) |
| **PostgreSQL 16 + `pgvector`** | **Azure Database for PostgreSQL Flexible Server** | **جاهز مباشرة** | يدعم امتداد `pgvector` مجاناً بدون رسوم ترخيص إضافية + متوافق مع ترحيلات Alembic الـ 6 |
| **ملفات المصادر (HTML/PDF Snapshots)** | **Azure Blob Storage (Hot/Cool LRS)** | **يتطلب طبقة تخزين صغيرة** | حفظ النسخ الخام للمصادر الحكومية بجانب `raw_response_sha256` للتدقيق القانوني |
| **الأسرار (`DATABASE_URL`, `LLM_API_KEY`, `ADMIN_API_KEY`)** | **Azure Key Vault + Managed Identity** | **إلزامي قبل الإنتاج** | يلغي تخزين الأسرار في `.env` مع تدوير تلقائي وصلاحيات RBAC |
| **السجلات والمراقبة** | **Azure Monitor + Application Insights** | **مطلوب للإنتاج** | تتبع زمن الرد، نسبة `LLM PASS` مقابل `Safe Fallback`، ونسبة الامتناع الآمن |
| **Ollama المحلي (`qwen3.5:2b-q4_K_M`)** | **يُحتفظ به كـ Dev Fallback** | **جاهز بالفعل** | `LLM_MODE=local` يعمل محلياً مجاناً للتطوير والاختبارات دون استهلاك رصيد سحابي |
| **النموذج اللغوي الأكبر** | **Microsoft Foundry (Serverless MaaS أولاً)** | **جاهز عبر `LLM_MODE=api`** | HAQI يدعم بالفعل OpenAI-compatible endpoints عبر `LLM_MODE=api` و `LLM_BASE_URL` |

---

## 3. مقارنة النماذج المرشّحة (لا نختار بناءً على عدد المعاملات فقط)

لا يكفي حجم النموذج وحده؛ معيار HAQI الحاسم هو **الالتزام الصارم بربط كل جملة عربية باستشهاد `[E#]` وعدم اختلاق الرسوم أو الشروط (Faithfulness & Citation Precision)** مع زمن استجابة وتكلفة مناسبين:

| النموذج | طريقة التشغيل | دقة الاستشهاد العربي المتوقعة | متطلبات GPU / Quota | الكلفة التقريبية | التوصية لـ HAQI |
| --- | --- | --- | --- | --- | --- |
| **`qwen3.5:2b-q4_K_M` (الحالي)** | محلي على RTX 3050 (Ollama) | مقاسة: `4/5` MOSS، `1/2` MOI (يرفض `EvidenceValidator` بعض الجمل) | 0 سحابياً (1.6 GB VRAM محلي) | **\$0 / شهر** | **ممتاز للتطوير والـ Demo المحلي** — غير كافٍ وحده للإنتاج العام |
| **`Qwen 3.5 4B` (مستضاف)** | Managed GPU / Container GPU | متوسطة-جيدة (تحسّن محدود على 2B لكنه يحتاج GPU مخصص دائماً إذا لم يتوفر Serverless) | GPU مخصص (`NC4as_T4_v3` أو مكافئ) | **\$380–\$550 / شهر** (ساعات GPU ثابتة) | **غير اقتصادي** إذا تطلّب GPU مخصص 24/7 |
| **`Qwen 3.5 9B` (مستضاف)** | Managed Compute / GPU | عالية في العربية والالتزام بالتعليمات الصارمة | GPU مخصص (`NCasT4_v3` / `A10` / `A100` — يتطلب موافقة Quota) | **\$500–\$1,100+ / شهر** (24/7) | مناسب فقط إذا وُجدت حاجة حتمية لعزل شبكة خاص وحمل مستمر كبير |
| **Serverless MaaS على Microsoft Foundry** (`Qwen3` / `Qwen2.5-32B` / `GPT-4o-mini` حسب المتاح في المنطقة والاشتراك) | Pay-as-you-go Serverless API | **عالية جداً** في العربية والالتزام بـ `[E#]` ومنع الهلوسة | **صفر GPU Quota مطلوب** (مدار بالكامل من Microsoft) | **بالـ Token فقط** (\$1–\$35 / شهر لأحمال Demo و Low) | **الخيار الموصى به أولاً** — أعلى جودة استشهاد بأقل تكلفة وبدون عوائق GPU Quota |

> **تحذير مهم حول كتالوج النماذج:** توافر طرازات `Qwen` محددة كـ Serverless مقابل Managed Compute يختلف حسب **منطقة Azure (Region)** ونوع الاشتراك. يجب التحقق الفعلي من بطاقة النموذج داخل **Microsoft Foundry Model Catalog** في الاشتراك المستهدف قبل الالتزام بنموذج بعينه.

---

## 4. التمييز الصريح بين مساري الترحيل

### المسار 1: ترحيل النموذج فقط (Model-Only Cloud Migration) — الأسرع والأرخص
- **ماذا ينتقل للسحابة؟** نقطة نهاية LLM فقط (Microsoft Foundry Serverless API).
- **ماذا يبقى محلياً؟** FastAPI + PostgreSQL/pgvector + React على الجهاز المحلي (أو خادم عرض واحد).
- **التعديل المطلوب في HAQI:** تغيير 3 متغيرات بيئة فقط (`LLM_MODE=api`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`).
- **التكلفة الشهرية:** **\$2 – \$20 / شهر** فقط (استهلاك التوكنات).
- **متى يُستخدم؟** لتحسين جودة الإجابات العربية والاستشهادات فوراً أثناء الـ Demo والاختبارات دون دفع تكاليف بنية تحتية سحابية كاملة.

### المسار 2: الترحيل الكامل للتطبيق (Full HAQI Cloud Migration) — للاستضافة العامة والإنتاج
- **ماذا ينتقل للسحابة؟** الواجهة (`Static Web Apps`) + الخلفية (`Container Apps`) + قاعدة البيانات (`PostgreSQL Flexible Server`) + الملفات (`Blob Storage`) + الأسرار (`Key Vault`) + المراقبة (`Application Insights`) + النموذج (`Microsoft Foundry`).
- **متى يُستخدم؟** عند إتاحة HAQI لمستخدمين خارجيين على الإنترنت مع اعتماد بشري رسمي ومصادقة فردية للمراجعين.

---

## 5. تقدير التكاليف الشهرية وافتراضات التوكنات (Estimated Monthly Costs — USD)

### افتراضات استهلاك التوكنات (لكل سؤال مواطن):
- **متوسط توكنات الإدخال (Prompt + 3 مقاطع دليل عربية):** `~1,800` input tokens.
- **متوسط توكنات الإخراج (إجابة عربية موجزة + `[E#]`):** `~250` output tokens.
- **افتراض سعر Serverless MaaS (نموذج عربي قوي مثل `Qwen` Serverless أو `GPT-4o-mini`):** `~\$0.15–\$0.40` لكل مليون input token و `~\$0.60–\$1.20` لكل مليون output token (أي نحو `\$0.0006–\$0.001` لكل سؤال).

### جدول التكاليف الشهرية المقارنة (Full Migration مع Serverless LLM):

| المورد على Azure | حمل العرض (Demo: 1,000 سؤال/شهر) | حمل منخفض (Low: 15,000 سؤال/شهر) | حمل متوسط (Medium: 100,000 سؤال/شهر) |
| --- | --- | --- | --- |
| **Azure Static Web Apps** | \$0 (Free tier) | \$9 (Standard SLA) | \$9 (Standard SLA) |
| **Azure Container Apps** (FastAPI + E5 CPU) | \$0–\$5 (ضمن المنحة المجانية + scale-to-zero) | \$20–\$35 (1 replica، 1 vCPU / 2 GiB) | \$65–\$110 (2–3 replicas، 2 vCPU / 4 GiB) |
| **PostgreSQL Flexible Server + pgvector** | \$16 (Burstable `B1ms`: \$12.41 + 32 GiB storage) | \$55 (Burstable `B2s`: \$49.64 + 32 GiB) | \$150–\$220 (General Purpose `D2ds_v4` + HA اختياري) |
| **Azure Blob Storage** (لقطات المصادر) | < \$1 | \$1–\$2 | \$3–\$5 |
| **Azure Key Vault** | < \$1 | < \$1 | \$1–\$2 |
| **Azure Monitor / App Insights** | \$0–\$2 (ضمن 5 GB المجانية) | \$5–\$10 | \$20–\$40 |
| **Microsoft Foundry (Serverless LLM Tokens)** | **\$1 – \$2** | **\$10 – \$18** | **\$60 – \$110** |
| **الإجمالي التقديري الشهري (مع Serverless LLM)** | **~\$18 – \$26 / شهر** | **~\$100 – \$130 / شهر** | **~\$308 – \$496 / شهر** |
| **الإجمالي إذا استُخدم Managed GPU (Qwen 4B/9B 24/7)** | **~\$400 – \$600 / شهر** | **~\$500 – \$750 / شهر** | **~\$800 – \$1,500+ / شهر** |

---

## 6. الشبكات، الأسرار، ترحيل البيانات، الخصوصية، والـ GPU Quota

### أ) الشبكات والأسرار (Networking & Secrets)
- تمكين HTTPS إجباري (`ANONYMOUS_COOKIE_SECURE=true`, `CORS_ORIGINS=https://<haqi-domain>`).
- ربط `Container Apps` بـ `Key Vault` عبر **System-Assigned Managed Identity** (صفر كلمات مرور في المتغيرات النصية).
- تقييد وصول `PostgreSQL Flexible Server` عبر Private Endpoint / VNet Integration مع تعطيل الوصول العام في الإنتاج.
- استبدال `X-Admin-Key` المشترك بـ **Microsoft Entra ID (OIDC)** للمراجعين قبل الإطلاق العام.

### ب) خطة ترحيل قاعدة البيانات (Database Migration Plan)
1. أخذ نسخة احتياطية نظيفة: `pg_dump --format=custom --no-owner haqi_acceptance_20261205 > haqi.dump`.
2. تفعيل امتداد `pgvector` في Azure PostgreSQL (`CREATE EXTENSION IF NOT EXISTS vector;`).
3. تشغيل ترحيلات Alembic (`alembic upgrade head` حتى `9e2f4a7c8b10`) أو استعادة `pg_restore` والتحقق من عدد الجداول الـ 14 والـ 14 متجه E5 وسجل `source_review_events`.

### ج) الخصوصية وإقامة البيانات (Privacy & Data Residency)
- **المناطق الأقرب لمصر:** `UAE North` (دبي) أو `West Europe` / `North Europe` (زمن استجابة شبكي `40–70 ms` من مصر).
- عند استخدام نموذج مستضاف على Azure، تنتقل نصوص أسئلة المواطنين ومقاطع الأدلة الحكومية إلى منطقة Azure المختارة (ضمن التزام Microsoft بعدم استخدام بيانات العملاء لتدريب النماذج).
- البحث الحكومي الرسمي (`OfficialGovernmentSearchService`) يرسل في وضع `sitemap` **صفر بيانات** لمحركات بحث خارجية، وفي وضع `api` يرسل مصطلحات خدمة منقّاة من PII فقط (`sanitize_search_query`).

### د) متطلبات GPU Region & Quota
- مسار **Serverless MaaS**: لا يتطلب طلب GPU Quota.
- مسار **Managed Compute GPU** (لـ Qwen 4B/9B): يتطلب تقديم طلب Quota مسبقاً لعائلات `NCasT4_v3` أو `NCads_A100_v4` في منطقة تدعم Microsoft Foundry GPU (قد يستغرق اعتماد الحصة 2–7 أيام عمل وقد لا يتاح في اشتراكات الطلاب/المجانية).

---

## 7. خطة التراجع والجهد التنفيذي المقدّر (Rollback & Effort)

- **خطة التراجع (Rollback Plan):**
  - في المسار 1 (Model-Only): إعادة `LLM_MODE=local` و `LLM_BASE_URL=http://127.0.0.1:11434/v1` في `.env` وإعادة تشغيل الخلفية خلال أقل من دقيقة.
  - في المسار 2 (Full Migration): الاحتفاظ بـ Container App Revision سابقة جاهزة للتراجع الفوري + نسخ يومية تلقائية لـ PostgreSQL Point-in-Time Restore (PITR) + إبقاء التشغيل المحلي متاحاً كنسخة احتياطية كاملة.
- **الجهد التنفيذي المقدّر:**
  - **المسار 1 (Model-Only):** `0.5 – 1` يوم عمل (إعداد Foundry Endpoint + اختبار الاستشهادات العربية).
  - **المسار 2 (Full Migration بدون مصادقة Entra ID):** `3 – 5` أيام عمل (IaC/Bicep، Containers، PostgreSQL + pgvector، Key Vault، CI/CD).
  - **المسار 2 الكامل للإنتاج العام (مع Entra ID للمراجعين + Blob Archiving + اختبارات حمل):** `8 – 12` يوم عمل.

---

## 8. الخطوات المقترحة قبل أي إنفاق سحابي
1. عدم تفعيل أي GPU مخصص 24/7 قبل إغلاق عوائق الإنتاج (مصادقة المراجعين الفردية والاعتماد البشري للمصادر).
2. إذا رغب الفريق في تجربة نموذج أقوى للعرض، يُنصح بالبدء بـ **المسار 1 (Model-Only Serverless)** بتكلفة `< \$5` للاختبار قبل الترحيل الكامل.
