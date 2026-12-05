# 09 — الاختبارات وضمان الجودة (Testing, Acceptance & QA Guide)

> **آخر تحديث:** 2026-12-05 | **الفرع:** `transfer/device-b-acceptance-2026-12-05`

يوضح هذا الدليل منظومة الاختبارات الكاملة في **HAQI (حقي)**، بما يشمل الاختبارات الآلية للخلفية (`pytest`)، وفحص جودة الكود (`ruff`)، وبناء الواجهة (`tsc` + `vite`)، واختبارات المتصفح الفعلية، واختبارات الاسترجاع والتقييم، وكيفية تفسير نتائج `PASS` و `FAIL` و `BLOCKED` بصدق هندسي كامل.

---

## 1. ملخص الوضع الحالي للاختبارات (تم التحقق منه فعلياً)

| الفئة | الأمر | الحالة الحالية | الملاحظات |
| --- | --- | --- | --- |
| **اختبارات الخلفية الكاملة** | `.venv\Scripts\pytest.exe backend/tests -q` | **PASS (`246 passed, 0 failed`)** | 38 ملف اختبار يغطي الوحدات والتكامل والأمان |
| **فحص الكود (Linter)** | `.venv\Scripts\ruff.exe check backend` | **PASS (`All checks passed!`)** | صفر أخطاء أو تحذيرات |
| **بناء الواجهة الأمامية** | `cd frontend; npm run build` | **PASS (`tsc -b && vite build`)** | اكتمل في `169 ms` بدون أخطاء TypeScript |
| **صحة الفروقات (Git)** | `git diff --check` | **PASS (`rc=0`)** | لا توجد مسافات زائدة أو أخطاء تنسيق |
| **اختبارات المتصفح الفعلية (Qwen 2B + Hybrid)** | Chrome CDP أمام الواجهة الحية `localhost:5173` | **PASS جزئي موثّق** | Admin `/review`: PASS، MOSS: `3/5` توليد مباشر + `2/5` fallback آمن، MOI Passport: `1/2` مباشر + `1/2` fallback آمن، Q6 الامتناع: PASS |

---

## 2. الأوامر الدقيقة لتشغيل الاختبارات (Windows 11 / PowerShell)

### أ) اختبارات الخلفية (Backend Pytest)
```powershell
# تشغيل جميع اختبارات الخلفية (38 ملفاً — 246 اختباراً)
.venv\Scripts\pytest.exe backend/tests -q

# تشغيل مع تفاصيل كل اختبار
.venv\Scripts\pytest.exe backend/tests -v

# تشغيل اختبارات محددة حسب الوحدة
.venv\Scripts\pytest.exe backend/tests/rag/test_evidence_validator.py -v
.venv\Scripts\pytest.exe backend/tests/test_mvp_acceptance_defects.py -v
.venv\Scripts\pytest.exe backend/tests/test_generated_answer_grounding.py -v
.venv\Scripts\pytest.exe backend/tests/retrieval/test_hybrid_retriever.py -v
.venv\Scripts\pytest.exe backend/tests/nlp/test_nlp_pipeline.py -v
.venv\Scripts\pytest.exe backend/tests/rag/test_llm_providers.py -v
.venv\Scripts\pytest.exe backend/tests/test_admin_auth.py -v
.venv\Scripts\pytest.exe backend/tests/test_haqi_backend.py -v
.venv\Scripts\pytest.exe backend/tests/ingestion/test_document_ingestion.py -v
```

### ب) فحص جودة الكود (Linting)
```powershell
.venv\Scripts\ruff.exe check backend
```

### ج) فحص وبناء الواجهة الأمامية (Frontend Type-Check & Build)
```powershell
Set-Location frontend
npm run build
# اختياري: فحص ESLint
npm run lint
```

### د) اختبارات المتصفح التلقائية (Playwright / Browser Tests)
```powershell
Set-Location frontend
npm run test:browser
```
> **ملاحظة:** يتطلب `npm run test:browser` تشغيل كل من الواجهة الأمامية (`http://localhost:5173`) والخلفية (`http://127.0.0.1:8000`) ووجود متصفح Chromium مثبّتاً.

### هـ) سكربتات قياس الاسترجاع والتقييم (Retrieval & Evaluation Benchmarks)
يحتوي المجلد `scripts/` على أدوات قياس محلية للمقارنة بين الاسترجاع المعجمي (BM25) والهجين (Hybrid BM25 + E5):
- `scripts/evaluate_retrieval.py` — تقييم جودة الاسترجاع (`Recall@K`, `MRR`) على أسئلة مرجعية.
- `scripts/benchmark_retrieval.py` — قياس زمن الاسترجاع وأداء التضمينات عبر أوضاع البحث المختلفة.
- `scripts/generate_model_comparison_dataset.py` و `scripts/validate_model_comparison_dataset.py` — توليد والتحقق من مجموعة بيانات مقارنة النماذج.

---

## 3. خريطة ملفات الاختبار في الخلفية (`backend/tests/` — 38 ملفاً)

| المجال | ملفات الاختبار الفعلية | ما الذي تختبره؟ |
| --- | --- | --- |
| **الاستناد ومنع الهلوسة** | `rag/test_evidence_validator.py`, `test_mvp_acceptance_defects.py`, `test_generated_answer_grounding.py`, `rag/test_answer_generator.py`, `rag/test_context_builder.py`, `rag/test_prompt_builder.py`, `rag/test_rag_pipeline_integration.py`, `rag/test_active_rag_service_integration.py`, `rag/test_retrieval_to_answer_integration.py` | التحقق من الاستشهادات `[E1]`, `[E2]`، تطبيع الأرقام العربية/الإنجليزية، كشف الجمل غير المدعومة، التبديل للـ fallback الآمن، والامتناع الكامل عند انعدام الدليل |
| **إعدادات واتصال LLM** | `rag/test_llm_provider.py`, `rag/test_llm_providers.py`, `rag/test_openai_provider.py` | التبديل بين `local` (Ollama) و `cloud` (OpenAI-compatible)، قفل `num_ctx=4096` و `think: false`، عدم كشف مفاتيح API، ومعالجة أخطاء الاتصال |
| **الاسترجاع والبحث الهجين** | `retrieval/test_hybrid_retriever.py`, `retrieval/test_fusion.py`, `retrieval/test_embeddings.py`, `retrieval/test_embedding_evaluator.py`, `retrieval/test_full_text_search.py`, `retrieval/test_reranking.py`, `retrieval/test_active_provenance_filter.py`, `retrieval/test_evaluation.py`, `retrieval/test_indexer.py`, `retrieval/test_boundaries.py`, `retrieval/test_keyword_adapter.py`, `retrieval/test_legacy_adapter.py`, `integration/test_pgvector_semantic_retrieval.py` | استرجاع BM25 العربي، الدمج بـ RRF مع `intfloat/multilingual-e5-small`، فلاتر `verified` فقط، وتكامل `pgvector` |
| **معالجة اللغة العربية (NLP)** | `nlp/test_nlp_pipeline.py`, `test_nlp_integration.py` | إزالة التشكيل والتطويل، توحيد الحروف العربية، واستخلاص الكيانات والنيات |
| **جلب المصادر والأمان** | `ingestion/test_document_ingestion.py`, `ingestion/test_document_chunker.py`, `ingestion/test_secure_fetcher.py`, `ingestion/test_source_registry.py`, `test_source_provenance.py` | قوائم السماح للدومينات الحكومية (`.gov.eg`)، منع SSRF، البصمتان التشفيريتان (`raw_content_sha256` و `extracted_content_sha256`)، وتقسيم الوثائق |
| **واجهات API والمصادقة والعقود** | `test_haqi_backend.py`, `test_admin_auth.py`, `test_anonymous_sessions.py`, `contract/test_contracts.py` | صحة مسارات FastAPI، حماية `/api/v1/admin/*` برأس `X-Admin-Key`، الجلسات المجهولة (`HttpOnly`), ومخططات العقود |
| **قاعدة البيانات والترحيلات** | `test_database_config.py`, `test_database_migrations.py` | إعدادات الاتصال بـ PostgreSQL و SQLite، وسلامة ترحيلات Alembic حتى `9e2f4a7c8b10` |

---

## 4. منهجية تفسير النتائج (PASS / FAIL / BLOCKED)

تلتزم تقارير القبول في HAQI بقواعد صارمة لمنع تضخيم النتائج أو إخفاء العيوب:

1. **PASS (نجاح فعلي):**
   - في اختبارات LLM: يجب أن يكون الجواب **مولّداً فعلياً من النموذج المحلي (`qwen3.5:2b-q4_K_M`)**، ومرتبطاً باستشهادات صحيحة `[E1]..[En]`، واجتاز `EvidenceValidator` بدون رفض.
   - في اختبارات الامتناع (`Safe Abstention`): يجب أن يرد النظام بـ `safe_abstention` مع `0` استشهادات و `0` روابط حكومية في DOM.
   - في اختبارات لوحة الأدمن: يجب حفظ الإعدادات وظهورها ونجاح اختبار الاتصال فعلياً مع حماية مفاتيح API.
2. **SAFE FALLBACK (ليس نجاحاً للنموذج!):**
   - عندما يرفض `EvidenceValidator` إجابة النموذج (مثلاً بسبب `unsupported_claims`) ويعيد النظام **رداً حتمياً موثّقاً (verified deterministic fallback)**، فإن **طبقة الأمان نجحت في منع الهلوسة**، لكن هذا الاختبار **لا يُحتسب أبداً كـ LLM PASS**.
3. **FAIL (فشل):**
   - حدوث هلوسة غير ممسوكة، أو استشهاد بمصدر غير معتمد، أو خطأ HTTP 500، أو تسريب إجابة من جهة حكومية لجهة أخرى.
4. **BLOCKED (محجوب / غير قابل للوصول):**
   - عندما يتعذر الوصول لمصدر حكومي خارجي (مثل `HTTP 403` أو انتهاء مهلة DNS/TCP أو حماية Anti-Bot) ولا يمكن التحقق من محتواه. لا يتم تجاوز الحجب ولا اختراع محتوى.

---

## 5. نتائج اختبارات القبول الفعلية الموثّقة (Qwen 3.5 2B + Hybrid BM25+E5)

أُجريت هذه الاختبارات على الجهاز الوحيد (Windows 11، RTX 3050 4GB VRAM، 16GB RAM) مع قاعدة البيانات المعزولة `haqi_acceptance_20261205` عبر متصفح Chrome فعلي على `http://localhost:5173`:

### أ) ملخص الاختبارات المرئية عبر المتصفح
| الاختبار | النطاق | النتيجة الصريحة | تفاصيل موثّقة |
| --- | --- | --- | --- |
| **Test A** | صفحة `/review` — لوحة إعدادات LLM | **PASS** | اتجاه RTL سليم (`dir="rtl"`)، عرض `local` / `ollama` / `qwen3.5:2b-q4_K_M`، بدون مفتاح API، ونجح اختبار الاتصال الحي مع Ollama |
| **Test B** | صفحة `/assistant` — 5 أسئلة عن تكافل وكرامة (`PILOT-MOSS-1`) | **3/5 LLM PASS** + **2/5 Safe Fallback** | نجح التوليد المباشر من Qwen 2B في: **Q2** (`4.10s`, `[E3]`)، **Q3** (`3.60s`, `[E3]`)، **Q5** (`5.65s`, `[E1],[E2]`). بينما رُفضت **Q1** (`14.79s` cold) و **Q4** (`4.11s`) لوجود `unsupported_claims` وتدخل الـ fallback الآمن |
| **Test C** | صفحة `/assistant` — سؤالان عن جواز السفر (`MOI-PASSPORT-2025-V2`) | **1/2 LLM PASS** + **1/2 Safe Fallback** | نجح التوليد المباشر في **P1** (`3.57s`, `[E1]`) مع صفر تسرب من MOSS؛ بينما رُفض **P2** (`3.59s`) وتدخل الـ fallback الآمن |
| **Test D** | صفحة `/assistant` — جلسة جديدة، سؤال Q6 (رخصة القيادة — مصدر غير معتمد) | **PASS** | امتناع آمن خلال `0.533s` (`safe_abstention`)، `0` استشهادات، `0` روابط حكومية في DOM |

### ب) أرقام الأداء المقاسة لـ `qwen3.5:2b-q4_K_M`
- **توزيع الذاكرة على RTX 3050 (4GB):** `100% GPU`، حجم النموذج المقيم `1.6 GB`، `CONTEXT: 4096`.
- **الاستجابة المباشرة من Ollama:** زمن بارد `6.528s`، سرعة التوليد الدافئ `61.17 tok/s`، زمن أول توكن (TTFT) `1.283s`.
- **مقارنة BM25 مقابل Hybrid BM25+E5 في الخلفية:**
  - **BM25 فقط:** زمن الرد `5.05–6.47s`، ذروة VRAM `2,405 MiB`.
  - **Hybrid BM25+E5 (`intfloat/multilingual-e5-small`):** زمن الاسترجاع `74.7–86.5 ms`، زمن الرد الكلي `2.57–3.60s`، ذروة VRAM `2,273 MiB`، استهلاك RAM `13,495 MB`.

---

## 6. قائمة التحقق قبل أي Merge أو Demo (Pre-Merge QA Checklist)

1. شغّل `.venv\Scripts\pytest.exe backend/tests -q` وتأكد من نجاح جميع الاختبارات (`0 failed`).
2. شغّل `.venv\Scripts\ruff.exe check backend` وتأكد من خلوه من الأخطاء.
3. شغّل `npm run build` داخل `frontend/` وتأكد من نجاح `tsc -b && vite build`.
4. شغّل `git diff --check` للتأكد من نظافة الملفات.
5. إذا عدّلت في `EvidenceValidator` أو `RAGService` أو الـ Prompts، أعد اختبار أسئلة القبول (MOSS + MOI + سؤال الامتناع Q6) وتأكد من عدم إضعاف قواعد التحقق أو كسر الامتناع الآمن.

---

**التالي:** [10 — سير عمل الفريق و GitHub](./10-team-workflow.md) | **السابق:** [08 — دليل الواجهة الأمامية](./08-frontend-and-ui.md) | **الفهرس:** [فهرس الدليل](./README.md)
