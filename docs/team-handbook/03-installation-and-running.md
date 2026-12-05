# 03 — دليل التثبيت والتشغيل الكامل على Windows 11 (Installation & Running Guide)

يوضح هذا الدليل خطوات إعداد وتشغيل **حقي (HAQI)** من الصفر على جهاز **Windows 11** واحد. جميع الأوامر أدناه مُختبرة فعلياً ومطابقة لملفات `compose.yaml` و `.env.example` و `backend/requirements.txt` و `frontend/package.json`.

> **تحذير أمني:** لا تضع كلمات مرور حقيقية أو مفاتيح `ADMIN_API_KEY` في Git أو في التقارير. جميع القيم في هذا الدليل أمثلة توضيحية آمنة (Placeholders) فقط.

---

## 1. المتطلبات الأساسية (Prerequisites)

- **Windows 11** مع ذاكرة RAM لا تقل عن `16 GB` وكارت شاشة NVIDIA (مُختبر على `RTX 3050 Laptop 4GB VRAM`).
- **Git** (تأكد من وجود `powershell.exe` و `cmd.exe` في متغير `PATH` للنظام: `C:\Windows\System32` و `C:\Windows\System32\WindowsPowerShell\v1.0`).
- **Python 3.11+** (مُختبر على `Python 3.14.3`).
- **Node.js 18+** و `npm` (مُختبر على `Node.js v24.19.0`).
- **Docker Desktop** مع تفعيل محرك Linux (`desktop-linux`).
- **Ollama** (مُختبر على `Ollama 0.32.5`) من [ollama.com/download](https://ollama.com/download).

---

## 2. استنساخ المستودع والتحقق من الفرع

**مجلد العمل:** أي مجلد تطوير محلي مناسب.

```powershell
git clone https://github.com/RipLinux/HAQI.git
cd HAQI
git checkout transfer/device-b-acceptance-2026-12-05
git status --short
```

---

## 3. إعداد النموذج المحلي عبر Ollama (`qwen3.5:2b-q4_K_M`)

يعمل Ollama كخدمة أصلية على Windows (خارج Docker) للاستفادة المباشرة من GPU:

```powershell
ollama --version
ollama pull qwen3.5:2b-q4_K_M
ollama list
```

**المخرج المتوقع:** ظهور `qwen3.5:2b-q4_K_M` بحجم `1.9 GB` تقريباً. تحقق من استجابة الخادم المحلي بدون أي مفتاح API:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:11434/v1/models" | ConvertTo-Json -Depth 3
```

> **ملاحظة مهمة حول الشبكة (Native vs Docker):**
> - عند تشغيل الـ Backend **أصلياً على Windows** (الإعداد القياسي الموصى به): استخدم `LLM_BASE_URL=http://127.0.0.1:11434/v1`.
> - إذا شغّلت الـ Backend **داخل حاوية Docker**: لن يرى `127.0.0.1` المضيف؛ يجب استخدام `LLM_BASE_URL=http://host.docker.internal:11434/v1` والتأكد من استماع Ollama على الواجهة المناسبة دون كشفه للإنترنت العام.

---

## 4. تشغيل البنية التحتية في Docker (PostgreSQL + pgvector و MLflow)

**مجلد العمل:** جذر المستودع (`HAQI/`).

1. انسخ ملف المتغيرات النموذجي (لا تقم أبداً بعمل commit لملف `.env`):

```powershell
Copy-Item .env.example .env
```

2. افتح `.env` واضبط `POSTGRES_PASSWORD` بقيمة محلية قوية.
3. شغّل خدمات قواعد البيانات وـ MLflow فقط عبر `compose.yaml`:

```powershell
docker compose up -d postgres mlflow
docker compose ps
```

**المخرج المتوقع:** حالتان `Up ... (healthy)` لكل من `haqi-postgres-1` (منفذ `5432`) و `haqi-mlflow-1` (منفذ `5000`).  
يقوم السكربت `docker/postgres/init/001-enable-pgvector.sql` تلقائياً بتفعيل امتداد `CREATE EXTENSION IF NOT EXISTS vector;` عند أول إنشاء لقاعدة البيانات.

> **تحذير صارم:** لا تشغّل `docker compose down -v` أو `docker volume prune` مطلقاً لأن ذلك يمسح وحدات التخزين الدائمة `haqi_postgres_data` و `haqi_mlflow_data`.

---

## 5. إعداد البيئة الافتراضية وتشغيل Backend (FastAPI)

**مجلد العمل:** جذر المستودع (`HAQI/`).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

### تطبيق هجرات Alembic على قاعدة البيانات المستهدفة

**مجلد العمل:** `HAQI\backend`.

```powershell
cd backend
$env:ENVIRONMENT = "development"
$env:DATABASE_URL = "postgresql+psycopg2://haqi:<YOUR_LOCAL_PG_PASSWORD>@127.0.0.1:5432/haqi_acceptance_20261205"

..\.venv\Scripts\alembic.exe -c alembic.ini upgrade head
..\.venv\Scripts\alembic.exe -c alembic.ini current
```

**المخرج المتوقع:** `9e2f4a7c8b10 (head)`.

### تشغيل خادم FastAPI بالوضع المحلي (`LLM_MODE=local`, `qwen3.5:2b-q4_K_M`)

```powershell
# توليد مفتاح إدارة مؤقت في الذاكرة فقط (لا يُحفظ في Git)
$bytes = New-Object byte[] 24
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$env:ADMIN_API_KEY = [System.BitConverter]::ToString($bytes).Replace('-', '').ToLower()

$env:ENVIRONMENT = "development"
$env:DATABASE_URL = "postgresql+psycopg2://haqi:<YOUR_LOCAL_PG_PASSWORD>@127.0.0.1:5432/haqi_acceptance_20261205"
$env:CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
$env:ANONYMOUS_COOKIE_SECURE = "false"
$env:LLM_MODE = "local"
$env:LLM_BASE_URL = "http://127.0.0.1:11434/v1"
$env:LLM_MODEL = "qwen3.5:2b-q4_K_M"
$env:LLM_API_KEY = ""
$env:LLM_TIMEOUT = "60"
$env:LLM_MAX_TOKENS = "512"
$env:LLM_CONTEXT_LENGTH = "4096"

# اختياري: تفعيل الاسترجاع الهجين (الافتراضي هو bm25)
$env:RETRIEVAL_MODE = "hybrid"
$env:EMBEDDING_MODEL_ID = "intfloat/multilingual-e5-small"

..\.venv\Scripts\uvicorn.exe main:app --host 127.0.0.1 --port 8000
```

---

## 6. تثبيت وتشغيل الواجهة الأمامية (React + Vite)

افتح نافذة Terminal ثانية في **مجلد العمل:** `HAQI\frontend`.

```powershell
cd frontend
npm install
npm run dev -- --host localhost --port 5173
```

**المخرج المتوقع:** `VITE ... ready` و `Local: http://localhost:5173/`.

---

## 7. فحوصات الجاهزية (Health & Readiness Verification)

في نافذة Terminal ثالثة:

```powershell
# 1. جاهزية قاعدة البيانات ومستوى هجرات Alembic
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/ready"

# 2. الحالة العامة وعدد الوثائق والمقاطع
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health"

# 3. حالة النموذج اللغوي واختبار الاتصال المحلي (باستخدام ADMIN_API_KEY من الجلسة)
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/admin/llm/status" -Headers @{ "X-Admin-Key" = $env:ADMIN_API_KEY }
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/admin/llm/test-connection" -Headers @{ "X-Admin-Key" = $env:ADMIN_API_KEY }
```

**المخرج المتوقع:**
- `/ready` → `{"status":"ready","database_engine":"postgresql_sqlalchemy"}`
- `/admin/llm/status` → `mode: "local"`, `provider_id: "ollama"`, `model_id: "qwen3.5:2b-q4_K_M"`, `api_key_configured: false`
- `/admin/llm/test-connection` → `reachable: true`, `model_available: true`, `error_code: null`

---

## 8. الأعطال الشائعة وحلولها (Troubleshooting)

| المشكلة | السبب المحتمل | الحل |
|---|---|---|
| `dockerDesktopLinuxEngine: The system cannot find the file specified` | محرك Docker Desktop غير مشغّل | شغّل Docker Desktop وانتظر حتى يستجيب `docker version`. |
| `Database schema is not migrated` عند تشغيل `uvicorn` | لم تُطبّق هجرات Alembic على القاعدة المستهدفة | شغّل `alembic -c alembic.ini upgrade head` بنفس `DATABASE_URL`. |
| `Admin API disabled: ADMIN_API_KEY is not set` (HTTP `503`) | متغير `ADMIN_API_KEY` غير مضبوط | عيّن `$env:ADMIN_API_KEY` قبل تشغيل `uvicorn`. |
| `connection_error` في اختبار اتصال Ollama | خدمة Ollama متوقفة أو المنفذ محجوب | تأكد من تشغيل Ollama واستجابة `http://127.0.0.1:11434/v1/models`. |
| فشل تحميل `intfloat/multilingual-e5-small` في وضع Hybrid | النموذج غير مخزّن محلياً في كاش HuggingFace (`local_files_only=True`) | قم بتنزيله مرة واحدة عبر `SentenceTransformer("intfloat/multilingual-e5-small")` أو ارجع إلى `RETRIEVAL_MODE=bm25`. |
