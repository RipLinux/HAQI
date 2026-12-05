# دليل فريق عمل حقي (HAQI Team Engineering Handbook)

**إصدار الدليل:** `v1.0-mvp-audit`  
**تاريخ آخر مراجعة:** `2026-12-05`  
**الفرع المرجعي (Branch):** `transfer/device-b-acceptance-2026-12-05` (Baseline HEAD: `5f72bd3`)  
**الحالة العامة للمشروع:** MVP محلي قيد الاختبار والتحسين — **غير جاهز للإنتاج (NOT PRODUCTION READY)**.

---

## الغرض من الدليل (Handbook Purpose)

يوفّر هذا الدليل المرجع الهندسي الشامل والموحّد لمشروع **حقي (HAQI)** باللغة العربية مع المصطلحات التقنية الإنجليزية القياسية. صُمّم الدليل ليتمكّن أي عضو جديد في الفريق — أو طالب هندسة أو مطوّر مبتدئ — من:

1. فهم رؤية المشروع ونطاق الـ MVP الفعلي مقابل ما هو مخطط مستقبلاً.
2. تثبيت وتشغيل النظام بالكامل محلياً على Windows 11 دون الاعتماد على محادثات سابقة غير موثقة.
3. تتبّع تدفق البيانات من المصدر الحكومي الرسمي حتى الإجابة الموثقة بالاستشهادات في الواجهة.
4. تشغيل الاختبارات (Unit / Integration / Browser / Benchmarks) والمساهمة بأمان في الكود.
5. تقديم عرض تقني صادق وواضح للمشروع أمام لجان التحكيم أو المراجعين.

> **قاعدة الدقة الصارمة:** كل معلومة في هذا الدليل مبنية مباشرة على فحص الشفرة المصدرية الفعلية (`backend/`, `frontend/`, `compose.yaml`, `.env.example`) ونتائج التشغيل الموثقة في [`docs/DEVICE_B_ACCEPTANCE_REPORT.md`](../DEVICE_B_ACCEPTANCE_REPORT.md). أي ميزة مخططة وليست مُنفّذة بعد (مثل **البحث الرسمي على الويب الحكومي — Official Government Web Search**) مُوسومة صراحةً بأنها **مخططة (Planned)**.

---

## الفئة المستهدفة (Intended Readers)

- مطوّرو الـ Backend وقواعد البيانات (FastAPI / SQLAlchemy / PostgreSQL + pgvector).
- مطوّرو معالجة اللغة العربية (Arabic NLP) والاسترجاع (BM25 / Embeddings / Hybrid RRF).
- مطوّرو الـ RAG والتوليد المحلي (Ollama / Grounding / Citation Validation).
- مطوّرو الواجهة الأمامية (React / TypeScript / Vite / Arabic RTL).
- مهندسو الجودة والاختبار والعرض التقديمي (QA & Demo Presenters).

---

## ترتيب القراءة المقترح (Recommended Reading Order)

| الترتيب | الملف | الموضوع | لمن يُنصح به أولاً؟ |
|---:|---|---|---|
| 01 | [01-project-overview.md](./01-project-overview.md) | نظرة عامة على المشروع والرؤية ونطاق الـ MVP | الجميع |
| 02 | [02-system-architecture.md](./02-system-architecture.md) | المعمارية التقنية الكاملة ومخططات Mermaid | الجميع |
| 03 | [03-installation-and-running.md](./03-installation-and-running.md) | دليل التثبيت والتشغيل الكامل على Windows 11 | الجميع (قبل أي تطوير) |
| 04 | [04-database-and-data-dictionary.md](./04-database-and-data-dictionary.md) | معمارية قواعد البيانات وقاموس الجداول والهجرات | Backend / Data / Retrieval |
| 05 | [05-sources-and-ingestion.md](./05-sources-and-ingestion.md) | المصادر الحكومية الرسمية ومسار الاستيعاب والتدقيق | Data Ingestion / Review |
| 06 | [06-llm-rag-and-grounding.md](./06-llm-rag-and-grounding.md) | النموذج المحلي Qwen 2B وـ Arabic NLP وـ Hybrid RAG والتحقق | NLP / Retrieval / RAG |
| 07 | [07-backend-api-and-admin.md](./07-backend-api-and-admin.md) | مرجع واجهات Backend API ولوحة الإدارة | Backend / Frontend |
| 08 | [08-frontend-and-ui.md](./08-frontend-and-ui.md) | دليل الواجهة الأمامية العربية RTL وتجربة المستخدم | Frontend / QA |
| 09 | [09-testing-and-qa.md](./09-testing-and-qa.md) | الاختبارات وضمان الجودة ونتائج القبول الفعلية | الجميع / QA |
| 10 | [10-team-workflow.md](./10-team-workflow.md) | سير عمل الفريق وـ GitHub وحدود ملكية الوحدات | الجميع |
| 11 | [11-demo-and-presentation-guide.md](./11-demo-and-presentation-guide.md) | دليل العرض التقديمي والديمو الحي وخطة الطوارئ | العرض التقديمي |
| 12 | [12-status-and-roadmap.md](./12-status-and-roadmap.md) | الحالة الحالية والقيود وخارطة الطريق القادمة | القيادة / الجميع |

---

## خريطة وثائق المشروع الأخرى (Project Documentation Map)

- [`README.md`](../../README.md) — نقطة الدخول المختصرة للمستودع.
- [`docs/DEVICE_B_ACCEPTANCE_REPORT.md`](../DEVICE_B_ACCEPTANCE_REPORT.md) — سجل القبول الهندسي الكامل والاختبارات الفعلية والقياسات الزمنية.
- [`docs/moss-takaful-karama-review-dossier.md`](../moss-takaful-karama-review-dossier.md) — ملف المراجعة البشرية للمصدر التجريبي `PILOT-MOSS-1`.
- [`docs/llm-deployment-device-b.md`](../llm-deployment-device-b.md) — دليل نشر واختبار النموذج المحلي والأسئلة المعتمدة.
- [`docs/architecture.md`](../architecture.md) و [`docs/api-contract.md`](../api-contract.md) و [`docs/data-contracts.md`](../data-contracts.md) — العقود والمستندات المرجعية السابقة.
- [`docs/team-reports/README.md`](../team-reports/README.md) — تقارير التسليم بين أعضاء الفريق.
- [`docs/infrastructure-setup.md`](../infrastructure-setup.md) و [`docs/setup.md`](../setup.md) — ملاحظات البنية التحتية والإعداد الأولي.
