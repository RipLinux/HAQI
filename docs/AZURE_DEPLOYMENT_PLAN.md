# HAQI — Actionable Azure for Students Deployment Plan (Awaiting Explicit Approval)

> **تاريخ الإعداد:** 2026-12-05 | **الحالة:** خطة جاهزة للتنفيذ — **لم يتم إنشاء أي موارد أو تسجيل Resource Providers بعد بانتظار موافقتك الصريحة**

---

## 1. فصل الخدمات (Azure مقابل المحلي مقابل API الاختياري)

| الفئة | الخدمات | السبب |
| --- | --- | --- |
| **على Azure (إلزامي للاستضافة العامة)** | Static Web Apps (`frontend`), Container Apps (`backend`), PostgreSQL Flexible Server + `pgvector`, Key Vault, ACR, Blob Storage, Log Analytics + App Insights | استضافة آمنة وموثوقة على الإنترنت مع HTTPS و RBAC ونسخ احتياطي |
| **تشغيل محلي مجاني (Development Fallback)** | Ollama + `qwen3.5:2b-q4_K_M`, Docker PostgreSQL, Vite Dev Server | تطوير واختبار مجاني 100% دون استهلاك رصيد Azure for Students |
| **API اختياري (موصى به للـ Demo والإنتاج)** | Microsoft Foundry Serverless LLM (أو أي OpenAI-compatible API عبر `LLM_MODE=api`) | تكلفة بالـ Token فقط (`~\$1–\$5/شهر` للـ Demo) بدلاً من GPU مخصص `\$400+/شهر` |
| **خدمات قد ترفع التكلفة (يُتجنب تشغيلها 24/7)** | Dedicated GPU Container / VM (`NCasT4_v3` / `A100`), PostgreSQL High Availability, Geo-Redundant Backups | تستهلك رصيد الـ \$100 الطلابي خلال أيام قليلة |

---

## 2. جدول الموارد المقترحة، المنطقة، الـ SKU، والتكلفة التقديرية

- **المنطقة المختارة:** **`francecentral`** (تم التحقق بالقراءة فقط أنها ضمن المناطق الـ 5 المسموح بها بسياسة اشتراك Azure for Students وهي الأقرب لمصر والأفضل دعماً لـ Container Apps + PostgreSQL 16/pgvector + ACR + Key Vault).

| # | اسم المورد المقترح | نوع المورد | Region | SKU | التكلفة التقديرية (Demo) | المصدر / الافتراض |
|---|---|---|---|---|---|---|
| 1 | `rg-haqi-demo-frc` | Resource Group | `francecentral` | — | \$0 | حاوية الموارد |
| 2 | `swa-haqi-frontend-demo` | Azure Static Web Apps | `westeurope` (Global Free) | `Free` | **\$0 / شهر** | Microsoft Azure SWA Free tier |
| 3 | `ca-haqi-backend-demo` + `cae-haqi-demo-frc` | Azure Container Apps | `francecentral` | Consumption (`1 vCPU / 2GiB`, `minReplicas=0`) | **\$0 – \$5 / شهر** | ضمن المنحة الشهرية المجانية (`180k vCPU-s`) + `scale-to-zero` |
| 4 | `pg-haqi-demo-<suffix>` | PostgreSQL Flexible Server 16 + `pgvector` | `francecentral` | `Standard_B1ms` (`1 vCore / 2 GiB`, `32 GiB` storage) | **~\$16 / شهر** (`\$12.41` compute + `\$3.68` storage) | يمكن إيقافه بين العروض (`az postgres flexible-server stop`) لخفض التكلفة لـ `~\$4–\$6/شهر` |
| 5 | `acrhaqidemo<suffix>` | Azure Container Registry | `francecentral` | `Basic` | **~\$5 / شهر** (`~\$0.167/day`) | تخزين صور Docker الخاصة بالخلفية |
| 6 | `sthaqidemo<suffix>` | Azure Blob Storage | `francecentral` | `Standard_LRS` | **< \$1 / شهر** | لقطات HTML/PDF للمصادر الرسمية |
| 7 | `kv-haqi-demo-<suffix>` | Azure Key Vault | `francecentral` | `Standard` (RBAC) | **< \$1 / شهر** | حفظ `DATABASE_URL` ومفاتيح API |
| 8 | `law-haqi-demo-frc` + `appi-haqi-demo-frc` | Log Analytics + App Insights | `francecentral` | `PerGB2018` | **\$0 – \$2 / شهر** | ضمن الـ 5 GB المجانية شهرياً |
| 9 | Microsoft Foundry Serverless LLM (اختياري) | Pay-as-you-go Tokens | مدعوم سحابياً | Serverless API | **\$1 – \$2 / شهر** (1,000 سؤال) | ~1,800 input + 250 output tokens/سؤال |
| — | **الإجمالي الشهري التقديري (Demo)** | — | — | — | **~\$23 – \$31 / شهر** (أو **~\$12–\$18** مع إيقاف PostgreSQL خارج أوقات العرض) | **يكفي رصيد \$100 الطلابي لـ 3.5 إلى 6+ أشهر** |

---

## 3. الاعتماديات بين الموارد (Dependencies)
1. `rg-haqi-demo-frc` ← جميع الموارد.
2. `law-haqi-demo-frc` ← `appi-haqi-demo-frc` و `cae-haqi-demo-frc`.
3. `acrhaqidemo<suffix>` + `kv-haqi-demo-<suffix>` + `pg-haqi-demo-<suffix>` ← `ca-haqi-backend-demo` (عبر System-Assigned Managed Identity مع أدوار `AcrPull` و `Key Vault Secrets User`).
4. `ca-haqi-backend-demo` (رابط HTTPS) ← `swa-haqi-frontend-demo` (`VITE_API_URL`).

---

## 4. خطوات التنفيذ بالترتيب (تُنفّذ فقط بعد موافقتك الصريحة)
1. **تسجيل مزودي الموارد الثلاثة غير المسجلين:**
   - `az provider register --namespace Microsoft.App`
   - `az provider register --namespace Microsoft.Web`
   - `az provider register --namespace Microsoft.DBforPostgreSQL`
2. **إنشاء Resource Group ونشر `infra/azure/main.bicep`:**
   - `az group create --name rg-haqi-demo-frc --location francecentral`
   - `az deployment group create --resource-group rg-haqi-demo-frc --template-file infra/azure/main.bicep --parameters envName=demo pgAdminPassword=<secure-prompt>`
3. **تهيئة قاعدة البيانات والبيانات المعتمدة:**
   - تفعيل `CREATE EXTENSION IF NOT EXISTS vector;` ثم `alembic upgrade head` واستعادة المصادر الـ 7 + الـ 14 متجه E5 (مع إبقاء `haqi_acceptance_20261205` المحلية سليمة).
4. **إعداد Microsoft Entra ID (OIDC) و GitHub OIDC:**
   - إنشاء App Registration لـ HAQI Admin/Reviewer roles (`HAQI.Admin`, `HAQI.Reviewer`) + Federated Credential لـ `.github/workflows/azure-deploy.yml` (دون تخزين أي كلمة مرور في GitHub).
5. **تشغيل النشر اليدوي عبر GitHub Actions** (`Azure Deploy (Manual OIDC)`) والتحقق من `/api/v1/ready` والواجهة العربية RTL.

---

## 5. الموافقات المطلوبة منك قبل التنفيذ
- [ ] الموافقة على تسجيل مزودي الموارد (`Microsoft.App`, `Microsoft.Web`, `Microsoft.DBforPostgreSQL`).
- [ ] الموافقة على إنشاء الموارد الواردة في الجدول أعلاه في `francecentral` بتكلفة تقديرية `~\$23–\$31/شهر` من رصيد `Azure for Students`.
- [ ] تحديد مسار الـ LLM السحابي المفضّل للعرض (Microsoft Foundry Serverless API مقابل الاحتفاظ بالتشغيل المحلي لـ Qwen 2B).


---

## 6. إعادة حساب التكلفة التفصيلية (تاريخ التقدير: 2026-12-05 — الثابت مقابل الاستهلاكي)

تمت مراجعة التقدير السابق (`$23–$31`) وفصل **التكاليف الثابتة (Fixed)** عن **التكاليف الاستهلاكية (Consumption-Based)** استناداً إلى تسعير Azure الرسمي في أوروبا (`francecentral`):

| المورد | نوع التكلفة | الحد الأدنى للعرض (Demo: 1,000 سؤال/شهر) | الاستخدام العادي (Low: 15,000 سؤال/شهر) | مخاطر التكاليف غير المتوقعة |
|---|---|---|---|---|
| **Azure Static Web Apps (`Free`)** | ثابت | **\$0.00** | \$9.00 (`Standard` SLA) | تجاوز 100 GB bandwidth شهرياً |
| **PostgreSQL Flexible Server (`B1ms` 1vCore/2GiB + 32GiB)** | **ثابت** (ما لم يُوقف) | **~\$16.09** (`\$12.41` compute + `\$3.68` storage) | ~\$53.32 (`B2s` 2vCore/4GiB + 32GiB) | **ترك الخادم يعمل 24/7** بين العروض + تجاوز النسخ الاحتياطي > 100% |
| **Azure Container Registry (`Basic`)** | **ثابت** | **~\$5.00** (`\$0.167/يوم`) | ~\$5.00 | تراكم صور Docker القديمة > 10 GB (`\$0.10/GB/شهر`) |
| **Azure Container Apps (`Consumption`)** | استهلاكي | **\$0.00 – \$3.00** (ضمن المنحة المجانية `180k vCPU-s` + `scale-to-zero`) | ~\$22 – \$35 (1 replica نشط) | ضبط `minReplicas >= 1` بدون حاجة أو هجمات طلبات غير محدودة |
| **Blob Storage (`Standard_LRS`) + Key Vault** | استهلاكي | **< \$0.50** | ~\$1.00 | عمليات قراءة/كتابة ضخمة غير مخزّنة مؤقتاً |
| **Log Analytics + App Insights** | استهلاكي | **\$0.00 – \$1.00** (ضمن 5 GB المجانية) | ~\$5.00 – \$10.00 | تسجيل `DEBUG` logs بشكل مفرط (`~\$2.30/GB` بعد الحد المجاني) |
| **Cloud LLM (Microsoft Foundry Serverless — اختياري)** | استهلاكي (Tokens) | **\$0.60 – \$2.00** (~1.8M input / 0.25M output tokens) | ~\$10.00 – \$18.00 | حلقات إعادة محاولة غير محدودة (تم منعها بـ `max_retries <= 3` و `RATE_LIMIT`) |
| **الإجمالي الثابت الشهري** | ثابت | **~\$21.09 / شهر** | **~\$67.32 / شهر** | — |
| **الإجمالي الاستهلاكي الشهري** | استهلاكي | **~\$1.10 – \$6.50 / شهر** | **~\$38.00 – \$64.00 / شهر** | — |
| **الإجمالي الكلي المتوقع** | ثابت + استهلاكي | **~\$22 – \$28 / شهر** (أو **~\$10 – \$14 / شهر** عند إيقاف PostgreSQL خارج أوقات العرض) | **~\$105 – \$131 / شهر** | — |

### استراتيجيات خفض التكلفة وحماية رصيد Azure for Students (\$100)
1. **إيقاف PostgreSQL خارج أوقات العرض:** `az postgres flexible-server stop` يوقف فوترة الـ Compute (`\$12.41`) ويبقي التخزين فقط (`\$3.68`) → يمدد رصيد \$100 لأكثر من **7 أشهر**!
2. **إبقاء `minReplicas: 0`** في Container Apps للعرض + تفعيل `RATE_LIMIT_ENABLED=true`.
3. **سياسة حذف الصور القديمة في ACR** (الاحتفاظ بآخر 5 صور فقط).
4. **تنبيهات الميزانية (Azure Budgets):** ضبط تنبيهات عند `\$20` و `\$50` و `\$80` قبل نفاد رصيد الطلاب.
5. **تحقق Static Web Apps Policy:** ملاحظة مهمة — `swa-haqi-frontend` يستخدم منطقة التحكم العالمية `westeurope` في Azure SWA؛ قبل النشر الفعلي يجب اختبار ما إذا كانت سياسة `Allowed resource deployment regions` تسمح بـ `Microsoft.Web/staticSites` في `westeurope` وإلا يُستضاف الـ frontend عبر `Blob Storage Static Website` أو `Container App` في `francecentral` بنفس التكلفة (`< \$1/شهر`).
