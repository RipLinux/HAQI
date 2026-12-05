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
