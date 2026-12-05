# 10 — سير عمل الفريق و GitHub (Team Workflow & Collaboration Guide)

> **آخر تحديث:** 2026-12-05 | **الفرع الحالي:** `transfer/device-b-acceptance-2026-12-05`

يحدد هذا الدليل كيفية تعاون أعضاء فريق **HAQI** على مستودع GitHub (`RipLinux/HAQI`)، وتوزيع الملكيات الموثّقة للوحدات، وقواعد الفروع والمراجعة (Pull Requests)، وتنسيق العقود المشتركة بين الخلفية والواجهة، ومنع تعارض ترحيلات قاعدة البيانات، وحماية الأسرار.

---

## 1. مخطط سير عمل الفريق على GitHub (Team Workflow Diagram)

```mermaid
flowchart LR
    MAIN["main (فرع محمي - مستقر دائماً)"] --> FEAT["feature/module-task (فرع ميزة جديد)"]
    FEAT --> DEV["تطوير محلي + اختبارات وحدة"]
    DEV --> CHECKS["بوابات الجودة المحلية (pytest + ruff + npm run build)"]
    CHECKS --> PR["فتح Pull Request نحو main"]
    PR --> REVIEW["مراجعة زميل (Code Review) + فحص العقود و Alembic"]
    REVIEW -->|مطلوب تعديلات| DEV
    REVIEW -->|موافقة + نجاح الفحوصات| MERGE["Squash / Merge في main"]
    MERGE --> SYNC["كل عضو يحدث فرعه من main"]
```

---

## 2. هيكل المستودع وملكية الوحدات الموثّقة (Documented Module Ownership)

استناداً إلى سجل تقارير الفريق في [docs/team-reports/README.md](../team-reports/README.md)، تتوزع المسؤوليات التقنية الأساسية كما يلي:

| العضو | المجال المسؤول عنه | المسارات الرئيسية في المستودع |
| --- | --- | --- |
| **Anas** | الاسترجاع والتضمينات (Retrieval & Embeddings) | `backend/app/modules/retrieval/`, `backend/app/services/retrieval_integration.py`, `scripts/evaluate_retrieval.py` |
| **Mohamed Hussein** | جلب المصادر والتقسيم (Data Ingestion) | `backend/app/modules/ingestion/` |
| **Ahmed Rabie** | معالجة اللغة العربية (Arabic NLP) | `backend/app/modules/nlp/`, `backend/app/services/nlp_integration.py` |
| **Maha** | الخلفية، قاعدة البيانات، والتقييم (Backend, DB & Evaluation) | `backend/main.py`, `backend/app/database.py`, `backend/app/models.py`, `backend/app/rag_schemas.py`, `backend/alembic/`, `backend/app/modules/evaluation/` |
| **Hassan** | خط أنابيب RAG والتحقق من الأدلة (RAG & Evidence Validation) | `backend/app/modules/rag/`, `backend/app/services/rag_service.py`, `backend/app/services/evidence_validator.py` |
| **Heba** | الواجهة الأمامية وتجربة المستخدم (Frontend & UI) | `frontend/src/`, `frontend/vite.config.ts`, `frontend/package.json` |

> **ملاحظة تنظيمية:** قبل تعديل ملف يقع ضمن نطاق عضو آخر (خاصة العقود المشتركة مثل `rag_schemas.py` أو `models.py` أو `api.ts`)، نسّق معه في الـ PR أو أضفه كمراجع (`Reviewer`).

---

## 3. سياسة الفروع والالتزامات (Branching & Commit Conventions)

استناداً إلى [docs/git-workflow.md](../git-workflow.md) و [CONTRIBUTING.md](../../CONTRIBUTING.md):

1. **الفرع `main` محمي:** لا يُسمح بالدفع المباشر (`git push origin main`) بدون مراجعة.
2. **تسمية الفروع:**
   - ميزة جديدة: `feature/<module>-<short-description>` (مثال: `feature/rag-arabic-citations`)
   - إصلاح عطل: `fix/<module>-<short-description>` (مثال: `fix/ingestion-pdf-encoding`)
   - توثيق: `docs/<topic>` (مثال: `docs/team-handbook`)
3. **تنسيق رسائل الـ Commit (Conventional Commits):**
   - `feat(rag): improve Arabic numeric claim validation`
   - `fix(ingestion): enforce gov.eg allowlist on redirects`
   - `docs(handbook): add API and admin reference`
   - `test(retrieval): add hybrid RRF regression tests`
   - `chore(alembic): add embedding vector index migration`
4. **حجم الـ PR:** اجعل كل PR مركزاً على هدف واحد واضح (أسهل في المراجعة وأقل عرضة للتعارض).

---

## 4. تنسيق العقود المشتركة (Shared Contract Sync)

أكثر مصدر للأعطال الصامتة بين الخلفية والواجهة هو تعديل شكل JSON في طرف دون الآخر:

- **مصدر الحقيقة في الخلفية:** [backend/app/rag_schemas.py](../../backend/app/rag_schemas.py) و [backend/main.py](../../backend/main.py)
- **المقابل في الواجهة الأمامية:** [frontend/src/types/api.ts](../../frontend/src/types/api.ts) و [frontend/src/services/api.ts](../../frontend/src/services/api.ts)

**القاعدة الإلزامية:** أي تغيير في حقل طلب/استجابة (إضافة، إعادة تسمية، تغيير نوع، أو تغيير `status` مثل `answered` / `safe_abstention`) يجب أن يرافقه:
1. تحديث فوري لملف `frontend/src/types/api.ts` و `frontend/src/services/api.ts`.
2. نجاح `npm run build` (`tsc -b`) للتحقق من عدم كسر أي مكون React.
3. تحديث اختبارات API في `backend/tests/test_haqi_backend.py` أو `backend/tests/test_admin_auth.py` أو `backend/tests/contract/test_contracts.py`.

---

## 5. تنسيق ترحيلات قاعدة البيانات (Alembic Migration Coordination)

توجد حالياً **6 ترحيلات خطية** تنتهي بالرأس `9e2f4a7c8b10`. لتجنب انقسام الرؤوس (`multiple heads` في Alembic):
1. قبل إنشاء ترحيل جديد، اسحب آخر تحديثات الفرع الأساسي وتأكد من الرأس الحالي عبر:
   ```powershell
   .venv\Scripts\alembic.exe -c backend/alembic.ini heads
   ```
2. لا تعدّل أبداً ملف ترحيل قديم سبق دمجه؛ أنشئ ترحيلاً جديداً فقط.
3. أبلغ الفريق فوراً عند فتح PR يحتوي على ترحيل جديد حتى لا يُنشئ عضوان ترحيلين متوازيين لنفس الـ `down_revision`.
4. تأكد أن الترحيل يعمل بسلاسة على PostgreSQL (البيئة الرسمية) ولا يكسر اختبارات SQLite المحلية.

---

## 6. بوابات الجودة قبل الدمج (Pre-Merge Gates)

لا يُعتمد أي PR للدمج قبل استيفاء جميع الشروط التالية:
- [ ] نجاح جميع اختبارات الخلفية: `.venv\Scripts\pytest.exe backend/tests -q`
- [ ] نجاح فحص الكود: `.venv\Scripts\ruff.exe check backend`
- [ ] نجاح بناء الواجهة: `cd frontend; npm run build`
- [ ] نظافة التنسيق: `git diff --check`
- [ ] عدم وجود أي أسرار أو كلمات مرور أو ملفات `.env` حقيقية أو قواعد بيانات محلية (`*.db`, `*.sqlite`) في الـ diff
- [ ] موافقة مراجع واحد على الأقل من الفريق (خاصة مالك الوحدة المعدّلة)

---

## 7. التعامل مع الأسرار والبيانات الحساسة (Secrets Hygiene)

- **ممنوع تماماً** رفع ملف `.env` أو مفاتيح `ADMIN_API_KEY` أو `LLM_API_KEY` أو كلمات مرور PostgreSQL الحقيقية أو أي بيانات شخصية لمواطنين إلى Git.
- استخدم دائماً `.env.example` كقالب بقيم وهمية آمنة (`CHANGE_ME`, `postgresql://haqi_user:CHANGE_ME@localhost:5432/haqi`).
- راجع مخرجات `git status` و `git diff --staged` قبل كل `git commit`.
- احتفظ بالنسخ الاحتياطية لقاعدة البيانات **خارج المستودع** (مثل `C:\HAQI-backups\`).

---

## 8. قائمة انضمام مساهم جديد (New Contributor Onboarding Checklist)

1. اقرأ [01 — نظرة عامة على المشروع](./01-project-overview.md) و [02 — معمارية النظام](./02-system-architecture.md).
2. جهّز بيئتك المحلية باتباع [03 — التثبيت والتشغيل على Windows 11](./03-installation-and-running.md).
3. تأكد من نجاح `pytest` و `ruff` و `npm run build` على جهازك قبل كتابة أي سطر كود.
4. راجع دليل وحدتك التخصصي:
   - قاعدة البيانات: [04 — قاعدة البيانات](./04-database-and-data-dictionary.md)
   - المصادر والجلب: [05 — المصادر والجلب](./05-sources-and-ingestion.md)
   - الذكاء الاصطناعي و RAG: [06 — LLM و RAG](./06-llm-rag-and-grounding.md)
   - الـ API والأدمن: [07 — Backend API](./07-backend-api-and-admin.md)
   - الواجهة الأمامية: [08 — Frontend & UI](./08-frontend-and-ui.md)
5. أنشئ فرعاً جديداً من الفرع المعتمد، نفّذ تعديلك مع اختباراتك، وافتح PR واضحاً.

---

**التالي:** [11 — دليل العرض التقديمي والـ Demo](./11-demo-and-presentation-guide.md) | **السابق:** [09 — الاختبارات وضمان الجودة](./09-testing-and-qa.md) | **الفهرس:** [فهرس الدليل](./README.md)
