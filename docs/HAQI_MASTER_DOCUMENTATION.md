# التوثيق المجمّع لمشروع حقي (HAQI — Master Documentation)

> **تنويه مهم:** **حقي (HAQI)** هو مشروع أكاديمي وهندسي مستقل لمساعدة المواطنين المصريين في فهم إجراءات الخدمات الحكومية بالاعتماد الحصري على المواقع الحكومية الرسمية (`.gov.eg`). المنصة **ليست** موقعاً حكومياً رسمياً ولا تتبع أي وزارة.

هذا الملف هو **المرجع المجمّع المختصر** للمشروع بالكامل (بديلاً سريعاً عن تصفح عشرات الملفات التفصيلية)، ويغطي الفكرة، الفريق، المعمارية، محرك الذكاء الاصطناعي، قاعدة البيانات، الواجهات، المصادر الرسمية، الأمان وإدارة `/review` عبر Microsoft Entra ID، النشر على Azure، الأداء، التشغيل المحلي، والقيود.

---

## 1. بطاقة المشروع والروابط الحية

| البند | التفاصيل المعتمدة |
| --- | --- |
| **اسم المشروع** | **HAQI (حقي)** — مساعد ذكاء اصطناعي موثّق للخدمات الحكومية المصرية |
| **الشعار** | *اعرف حقك، افهم الإجراءات، وخد خطوتك الجاية بثقة* |
| **الفريق** | **Hassan Ali** (AI & RAG) · **Mohamed Hussein** (Data & KB) · **Ahmed Rabie** (Arabic NLP) · **Anas** (Retrieval & Infra) · **Heba** (Frontend & UX) · **Maha** (Backend & DB) |
| **الواجهة الحية (Azure)** | https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io |
| **الخادم الخلفي (API)** | https://ca-haqi-backend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io |
| **دليل المصادر الموثّقة** | https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/sources |
| **صفحة الإدارة والمراجعة** | https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review |
| **المستودع والفرع** | `https://github.com/RipLinux/HAQI` — الفرع النشط: `transfer/device-b-acceptance-2026-12-05` (`main` محمي) |
| **إصدار الإنتاج المنشور** | **`3ec68e0`** (`haqi-backend:3ec68e0` + `haqi-frontend:3ec68e0`، CI run `47658407163` = `success`) |

---

## 2. المشكلة، الحل، والمنهجية

يواجه المواطن المصري تشتت الإجراءات عبر عشرات البوابات الرسمية وانتشار مدونات غير رسمية برسوم قديمة، بينما تقع نماذج الذكاء الاصطناعي العامة في خطأ **الهلوسة** باختلاق رسوم أو شروط غير صحيحة.

**حل حقي (`Verified-Evidence-Only RAG`):**
1. **فهم العامية المصرية والفصحى**: تطبيع عربي وتوسيع مرادفات يومية (*بطاقة بدل فاقد*، *تجديد الباسبور*، *تكافل وكرامة*، *شهادة ميلاد كمبيوتر*).
2. **استرجاع هجين من مصادر `.gov.eg` معتمدة فقط**: دمج `BM25` النصي مع نموذج `INT8 ONNX intfloat/multilingual-e5-small` (`118 MB`، `384` بُعداً) داخل `PostgreSQL 16 + pgvector 0.8.7` عبر `RRF` + توجيه صارم للجهة المختصة (`authority_routing`).
3. **توليد سريع وتوثيق لكل جملة**: عبر **Azure AI `gpt-4.1-mini`** مع مدقق الأدلة `EvidenceValidator` لربط كل جملة خبرية بـ `[E#]` ورابط `.gov.eg` مباشر، وحظر اختلاق أي رسوم أو ادعاء «مجاناً» دون دليل.
4. **الامتناع الآمن (`Safe Abstention`)**: عند غياب الدليل الرسمي أو خروج السؤال عن النطاق (بنوك خاصة، أسعار الذهب، تأشيرات أجنبية)، يمتنع النظام بشفافية تامة بدلاً من التخمين.

---

## 3. المعمارية العامة للنظام

```mermaid
flowchart LR
    U["المواطن / المراجع\n(RTL Desktop & Mobile)"] --> FE["React + TypeScript + Vite\nca-haqi-frontend-demo"]
    FE -->|HTTPS / SSE| BE["FastAPI (29 Routes)\nca-haqi-backend-demo"]
    BE --> CACHE["Bounded In-Process Cache\n(Embeddings + Public Answers)"]
    BE --> RET["Hybrid Retriever (210-250 ms)\nBM25 + INT8 ONNX E5 (384-d) + RRF"]
    RET --> DB[("Azure PostgreSQL 16\n+ pgvector 0.8.7\n13 Tables, 41 Indexes")]
    BE --> AUTH["Microsoft Entra ID (OIDC)\nHAQI.Admin & HAQI.Reviewer"]
    BE --> LLM["Azure AI gpt-4.1-mini\n(Key Vault: kv-haqi-demo-grjjly)"]
    BE -.-> OLLAMA["Standby Ollama\nqwen3.5:2b-q4_K_M (0 replicas, $0)"]
    LLM --> VAL["EvidenceValidator\n[E#] Citations + Safe Abstention"]
    VAL --> FE
```

---

## 4. قاعدة المعرفة الرسمية وتنظيف المصادر المرفوضة

- **الفهرس العام النشط (`/sources` و `GET /api/v1/documents`):** **151 وثيقة رسمية `.gov.eg` موثّقة ومعتمدة** (`240` مقطعاً نشطاً، `234` متجهاً نشطاً بدقة `384` بُعداً، `0` مصادر مرفوضة، `0` معلق) موزعة على **8 جهات مصرية**:
  1. بوابة مصر الرقمية / خدمات مصر (`khadamatmisr`)
  2. وزارة الداخلية (`moi`)
  3. وزارة التضامن الاجتماعي (`moss`)
  4. الهيئة القومية للتأمين الاجتماعي (`nosi`)
  5. محافظة القاهرة (`cairo`)
  6. وزارة العمل (`mol`)
  7. مصلحة الضرائب المصرية (`eta`)
  8. جهاز حماية المستهلك (`cpa`)

- **السجلات المرفوضة الـ 5 (مُستبعَدة تماماً من العرض العام وRAG، ومحفوظة تدقيقياً تحت `GET /api/v1/admin/documents` فقط):**

| السجل المرفوض | سبب الرفض | البدائل الرسمية الموثّقة النشطة |
| --- | --- | --- |
| `CSO-NID-2025-V3` | بوابة `cso.moi.gov.eg` قديمة خلف تسجيل دخول | 6 مصادر `khadamatmisr.gov.eg` (`KM-NID-RENEW`, `FIRST`, `DAMAGED`, `UPDATE`, `APPROVE`, `FINES`) |
| `CSO-CERT-2025-V2` | فشل استخراج عام للصفحة القديمة | 5 مصادر `khadamatmisr.gov.eg` (`KM-BIRTH-FIRST`, `REISSUE`, `FAMILY`, `MARRIAGE`, `DEATH`) |
| `MOSS-PENSION-2025-V2` | سجل مكرر للوثيقة المعتمدة | `PILOT-MOSS-1` (`moss.gov.eg`، 5 مقاطع) |
| `MOL-EMPLOYMENT-CERTIFICATE-2026` | رابط `manpower.gov.eg` قديم لا يستجيب | `MOL-QA-GUIDE-PDF` (`labour.gov.eg`، 49 مقطعاً) |
| `NOSI-INSURANCE-PERIODS` | بيانات اشتراك شخصية خلف دخول مواطن (لا نتجاوز الدخول) | 8 مصادر إرشادية عامة موثّقة (`NOSI-*` و `KM-NOSI-*`) |

---

## 5. قاعدة البيانات وواجهات البرمجة (Database & API)

### قاعدة البيانات (`PostgreSQL 16 + pgvector 0.8.7` — `Alembic 9e2f4a7c8b10`)
**13 جدولاً و41 فهرساً** مقسمة لأربع مجموعات:
- **الحوكمة والمصادر**: `government_authorities`, `official_documents`, `document_content_versions` (بصمة `SHA-256`), `source_review_events` (سجل التدقيق).
- **الاسترجاع والمتجهات**: `service_chunks`, `document_embeddings` (`vector(384)`).
- **الجلسات والخصوصية**: `anonymous_identities` (كوكي مشفر 30 يوماً بلا رقم قومي), `users`, `chat_sessions`, `chat_messages`.
- **الجودة والتقييم**: `contradiction_flags`, `user_feedback`, `evaluation_runs`.

### أبرز نقاط الـ API (`backend/main.py` — 29 نقطة نهاية)
- **الصحة والجاهزية**: `GET /`, `GET /api/v1/health`, `GET /api/v1/ready`
- **المحادثة والبث المباشر**: `POST /api/v1/chat`, `POST /api/v1/chat/stream` (SSE)
- **الجلسات المجهولة**: `POST/GET/DELETE /api/v1/sessions`, `POST /api/v1/identity/rotate`, `POST /api/v1/identity/logout`
- **الخدمات والمصادر العامة (الموثّقة فقط)**: `GET /api/v1/services`, `GET /api/v1/services/{slug}`, `POST /api/v1/services/{slug}/check-eligibility`, `GET /api/v1/authorities`, `GET /api/v1/documents` (`?verified_only=true`)
- **الإدارة والمراجعة (محمية بـ Entra ID)**: `GET /api/v1/admin/documents` (السجل الكامل شاملاً المرفوضات), `POST /api/v1/authorities`, `POST /api/v1/documents`, `POST /api/v1/documents/{doc_code}/ingest`, `GET /api/v1/documents/{doc_code}/review-package`, `POST /api/v1/documents/{doc_code}/reviews`, `GET/POST /api/v1/contradictions`, `GET/POST /api/v1/admin/llm/*`, `POST /api/v1/validate`, `POST/GET /api/v1/evaluation/*`

---

## 6. الإدارة، الأمان، والدخول على `/review` (Microsoft Entra ID)

> **في بيئة الإنتاج على Azure، تُدار المنصة بالكامل عبر Microsoft Entra ID (`ADMIN_AUTH_MODE=oidc`) ولا يوجد مفتاح إدارة مشترك (`ADMIN_API_KEY`) مطلوب في الإنتاج.**

- **رابط شاشة الإدارة والمراجعة:** `https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io/review` (أو `/review/{doc_code}`).
- **تطبيق Entra ID:** `HAQI-Demo-Backend` (`App ID: 2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee` | `Audience: api://2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee` | `Tenant: 0bc92751-071a-4e2c-a48b-633206fef374`).
- **الأدوار المفروضة من الخادم (`backend/app/security/auth.py`):**
  - **`HAQI.Admin`**: كامل الصلاحيات (تسجيل الجهات والوثائق، الاستيعاب، فحص LLM، التقييم، والمراجعة).
  - **`HAQI.Reviewer`**: استعراض `/api/v1/admin/documents` و`/review-package`، اعتماد/رفض المصادر، وحسم التناقضات.
  - **المواطن العادي**: بدون صلاحيات إدارية (`401`/`403`).
- **منح الصلاحية وتسجيل الدخول:**
  1. من Azure Portal: **Microsoft Entra ID → Enterprise applications → `HAQI-Demo-Backend` → Users and groups → + Add user/group** ثم إسناد `HAQI Admin` أو `HAQI Reviewer`.
  2. للحصول على رمز وصول قصير العمر:
     ```powershell
     az login --tenant 0bc92751-071a-4e2c-a48b-633206fef374
     az account get-access-token --resource api://2c2eaf7d-3a3f-45e1-85a7-c2687e93a5ee --query accessToken -o tsv
     ```
  3. لصق الرمز في شاشة `/review` (يُحفظ في ذاكرة React فقط ولا يُخزّن في المتصفح؛ وتُرسله الواجهة تلقائياً كـ `Authorization: Bearer <token>`).
- **الأسرار التشغيلية (`Azure Key Vault`):** محفوظة في `kv-haqi-demo-grjjly` (`rg-haqi-demo-frc`) وتشمل `database-url` و`azure-ai-api-key`. في **التطوير المحلي فقط** (`ADMIN_AUTH_MODE=api_key`) يُستخدم `ADMIN_API_KEY` داخل `.env` غير المرفوع على Git.
- **الخصوصية والحماية:** لا يُجمع رقم قومي أو هاتف، الكوكيز `HTTP-only Secure SameSite=Lax`، تحديد معدل `60 req/min`، تشفير TLS و`sslmode=require`، حظر SSRF خارج `.gov.eg`، وفحص الأسرار = `0`.

---

## 7. البنية السحابية على Azure، الأداء، ونتائج التقييم

| المقياس | النتيجة المقاسة فعلياً (`3ec68e0`) |
| --- | --- |
| **ترقية التوليد (`qwen3.5:2b` CPU → `gpt-4.1-mini`)** | الاستدلال: `12.15 s` → **`1.64 s`** (`7.4×` أسرع) · TTFT: `9.12 s` → **`1.53 s`** · السرعة: **`71.3 tok/s`** |
| **الاستجابة الحية على Azure (E2E)** | **`2.23 s`** طازج دافئ (`3.17 s` مع Cold Start) · **`0.96 s`** من الكاش · الاسترجاع الهجين **`210–250 ms`** |
| **اختبار التزامن الحي (Load Test)** | **`10/10`** مستخدمين متزامنين (`0%` خطأ، `P50 = 2.84 s`, `P95 = 4.70 s`) |
| **تقييم الجودة (100 سؤال)** | **`100 / 100`** (50 مدعوم، 15 متابعة، 10 غامض، 15 خارج النطاق، 10 عدائي/جهات جديدة) |
| **اختبار المتصفح الحي (Playwright)** | **6/6** مقترحات، **12/12** توليد LLM مباشر (`0` Fallback)، `/sources` يعرض **151** موثقاً (`0` مرفوض)، موبايل `390px` RTL (`overflowX=false`, `0` أخطاء) |
| **الاختبارات الآلية وCI** | **286 passed** (`pytest` شاملاً `pgvector` وعزل المرفوضات)، `ruff` نظيف، بناء Vite نظيف، CI (`47658407163`) ناجح |
| **موارد Azure والتكلفة المقدرة** | `rg-haqi-demo-frc` (`francecentral` + PostgreSQL في `spaincentral`) بتكلفة **~$22–$25/شهر** (بدلاً من ~$35–$48 بعد ضبط Ollama على `minReplicas: 0`) |

---

## 8. التشغيل المحلي السريع (Quick Start)

```powershell
# 1. إعداد البيئة المحلية
git clone https://github.com/RipLinux/HAQI.git
cd HAQI
Copy-Item .env.example .env

# 2. تشغيل الخادم الخلفي والترحيلات
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
.\.venv\Scripts\alembic.exe -c backend\alembic.ini upgrade head
.\.venv\Scripts\uvicorn.exe backend.main:app --reload --port 8000

# 3. تشغيل الواجهة الأمامية (في نافذة طرفية منفصلة)
cd frontend
npm install
npm run dev

# 4. تشغيل فحوصات الجودة
.\.venv\Scripts\pytest.exe backend/tests -q
.\.venv\Scripts\ruff.exe check backend
cd frontend && npm run build
```

---

## 9. القيود الصريحة وخارطة الطريق المستقبلية

- **القيود الحالية:**
  1. الاعتمادات الحالية للوثائق الـ 151 مؤقتة لاختبار قبول MVP وتستلزم مراجعة وتوقيع خبراء قانونيين قبل أي إطلاق رسمي للجمهور.
  2. النظام إرشادي فقط؛ لا ينفذ معاملات أو مدفوعات ولا يدخل حسابات المواطنين الخاصة (مثل مدد التأمين الشخصية).
  3. التغطية الحالية 8 جهات رسمية بواجهة نصية فقط؛ وأول طلب بعد السكون (Cold Start) يستغرق ~`3–5 s` لتحميل نموذج ONNX (`118 MB`).
- **المرحلة الثانية (Future Work):** فحص أسبوعي آلي لتغييرات `.gov.eg` عبر `SHA-256`، إضافة وزارات الصحة والتعليم والشهر العقاري، الترقية إلى `Azure Cache for Redis`، وإضافة التفاعل الصوتي بالعامية المصرية (`STT/TTS`).

---

## 10. خريطة الملفات التفصيلية وحزمة العرض

- **حزمة العرض النهائي (40 دقيقة — إنجليزية كاملة على القالب الرسمي):** `presentation/HAQI_Final_Presentation.pptx` · `presentation/HAQI_Final_Presentation.pdf` · `presentation/HAQI_Speaker_Notes_EN.md` · `presentation/HAQI_Demo_Script_EN.md` · `presentation/HAQI_Defense_QA_AR.md` · `presentation/HAQI_One_Page_Summary_AR.md`.
- **الوثائق التفصيلية (عند الحاجة للتعمق):** `docs/SYSTEM_ARCHITECTURE.md` · `docs/AI_AND_RAG_DOCUMENTATION.md` · `docs/DATABASE_DOCUMENTATION.md` · `docs/API_DOCUMENTATION.md` · `docs/ADMIN_ACCESS_AND_SOURCE_MANAGEMENT.md` · `docs/DEPLOYMENT_GUIDE.md` · `docs/PERFORMANCE_REPORT.md` · `docs/AI_QUALITY_EVALUATION.md` · `docs/SOURCE_COVERAGE_MATRIX.md` · `docs/USER_GUIDE_AR.md`.
