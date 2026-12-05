# 02 — المعمارية التقنية الكاملة للنظام (Complete System Architecture)

## نظرة معمارية عامة

يعمل **حقي (HAQI)** حالياً كمعمارية محلية متكاملة على جهاز واحد (Single-Machine Architecture — Windows 11) تفصل بوضوح بين:

- **خدمات البنية التحتية داخل Docker Desktop:**
  - `haqi-postgres-1` (`pgvector/pgvector:pg16`, منفذ `5432`) — قاعدة البيانات الرئيسية وقواعد القبول (`haqi`, `haqi_acceptance_20261205`).
  - `haqi-postgres` (`pgvector/pgvector:pg16`, منفذ `5433`) — حاوية التطوير المستقلة (`haqi_dev`).
  - `haqi-mlflow-1` (`docker/Dockerfile.mlflow`, منفذ `5000`) — تتبّع تجارب الاسترجاع والتقييم.
- **العمليات الأصلية على Windows 11 (Native Processes):**
  - **Ollama (`0.32.5`)** على `127.0.0.1:11434` مستفيداً من كارت الشاشة **NVIDIA RTX 3050 Laptop GPU (4GB VRAM)** لتشغيل `qwen3.5:2b-q4_K_M` بنسبة `100% GPU`.
  - **خادم FastAPI الخلفي** (`uvicorn main:app --host 127.0.0.1 --port 8000`) عبر البيئة الافتراضية `.venv` (Python 3.14.3).
  - **خادم الواجهة الأمامية Vite** (`npm run dev -- --host localhost --port 5173`) مع Proxy مدمج يوجّه `/api/v1/*` إلى `http://127.0.0.1:8000` (`frontend/vite.config.ts`).

---

## مسؤوليات المكونات الأساسية (Component Responsibilities)

| المكون | التقنية / الملف المرجعي | المسؤولية |
|---|---|---|
| **الواجهة الأمامية** | React + TypeScript + Vite (`frontend/src/`) | واجهة عربية RTL للمواطن (`/assistant`, `/services`, `/document-check`, `/sources`) ولوحة الإدارة (`/review`). |
| **طبقة API** | FastAPI + Pydantic (`backend/main.py`, `backend/app/rag_schemas.py`) | `27` نقطة نهاية، حماية الهوية المجهولة عبر HttpOnly Cookie (`backend/app/security/anonymous.py`)، وحماية مسارات الإدارة بـ `X-Admin-Key`. |
| **طبقة التخزين والهجرات** | SQLAlchemy 2.0 + Alembic (`backend/app/models.py`, `backend/app/database.py`, `backend/alembic/`) | `14` جدولاً قياسياً في PostgreSQL + pgvector، مع دعم متوافق لـ SQLite التطويري (`backend/haqi_local.db`). |
| **الجلب الآمن والاستيعاب** | `backend/app/modules/ingestion/secure_fetcher.py`, `ingestor.py` | جلب HTTPS صارم، حماية SSRF (رفض العناوين الخاصة)، التحقق من إعادة التوجيه داخل النطاق، استخراج HTML/PDF، وبصمات SHA-256 المزدوجة. |
| **معالجة اللغة العربية** | `backend/app/modules/nlp/`, `backend/app/services/nlp_integration.py` | تطبيع النص العربي، تحويل العامية المصرية، استخراج النية (`intent`) والكيانات، إدارة سياق المتابعة، ورصد الأسئلة خارج النطاق أو القانونية. |
| **الاسترجاع الهجين** | `backend/app/services/retrieval_integration.py`, `backend/app/modules/retrieval/` | تصفية صارمة للمصادر الموثقة فقط، بحث معجمي BM25، بحث دلالي بـ `intfloat/multilingual-e5-small` + pgvector، ودمج بـ Reciprocal Rank Fusion (`k=60`). |
| **التوليد المحلي (LLM)** | `backend/app/modules/rag/llm/openai_compatible.py`, `openai_provider.py` | تجريد مزود LLM؛ `OllamaLocalProvider` يتصل بـ `/api/chat` بسياق مقيد `num_ctx=4096` و `think: false` دون مفتاح API ودون رجوع خارجي. |
| **التحقق من الأدلة والأمان** | `backend/app/modules/rag/evidence_validator.py`, `backend/app/services/evidence_validator.py` | فحص هوية الجهة الرسمية، التحقق الإلزامي من `[E#]` في كل جملة، الفحص العربي المتوازن والرقمي، والامتناع الآمن أو البديل الحتمي الموثق. |

---

## المخطط 1 — المعمارية عالية المستوى (High-Level System Architecture)

```mermaid
flowchart TD
    Citizen["المواطن / المشرف (Browser RTL)"] --> Frontend["React + TypeScript + Vite (localhost:5173)"]
    Frontend -->|"/api/v1 Proxy"| API["FastAPI Backend (127.0.0.1:8000)"]

    subgraph Core["HAQI Backend Pipeline"]
        API --> Auth["Anonymous Cookie / X-Admin-Key"]
        API --> NLP["Arabic NLP & Dialect Mapping"]
        NLP --> Ret["Hybrid Retrieval (BM25 + E5 RRF)"]
        Ret --> EV1["Evidence Validation & Authority Gate"]
        EV1 -->|"Sufficient Evidence"| Prompt["PromptBuilder + ContextBuilder"]
        Prompt --> LLM["OllamaLocalProvider (qwen3.5:2b-q4_K_M)"]
        LLM --> EV2["Citation & Arabic Grounding Validator"]
        EV1 -->|"Insufficient / Out-of-Scope"| Abstain["Safe Abstention (0 Citations)"]
    end

    subgraph Ingestion["Official Source Ingestion"]
        API --> Fetch["Secure Fetcher (HTTPS + SSRF Guard)"]
        Fetch --> Extract["HTML/PDF Extractor + Dual SHA-256"]
        Extract --> Chunker["Chunker + Intent Inference"]
        Chunker --> Review["Human / Provisional AI Review Gate"]
    end

    Ret --> PG[("PostgreSQL 16 + pgvector")]
    Review --> PG
    LLM --> Ollama["Native Ollama (127.0.0.1:11434)"]
    API -.->|"Optional Tracking"| MLflow["MLflow (localhost:5000)"]
```

---

## المخطط 2 — معمارية النشر والتشغيل الفعلي (Runtime Deployment Architecture)

```mermaid
flowchart LR
    subgraph WinHost["Windows 11 Host (16GB RAM, RTX 3050 4GB VRAM)"]
        Browser["Chrome / User Browser"]
        Vite["Vite Dev Server :5173 (Node.js v24)"]
        Uvicorn["FastAPI / Uvicorn :8000 (Python 3.14 .venv)"]
        E5["SentenceTransformer CPU (multilingual-e5-small)"]
        Ollama["Ollama 0.32.5 :11434 (100% GPU: qwen3.5:2b-q4_K_M)"]
        SQLite[("backend/haqi_local.db (Legacy SQLite)")]

        Browser --> Vite
        Vite -->|"/api/v1"| Uvicorn
        Uvicorn --> E5
        Uvicorn -->|"POST /api/chat + GET /v1/models"| Ollama
        Uvicorn -.->|"When SQLite URL configured"| SQLite
    end

    subgraph Docker["Docker Desktop (desktop-linux)"]
        PG5432[("haqi-postgres-1 :5432\nDBs: haqi, haqi_acceptance_20261205\nVolume: haqi_postgres_data")]
        PG5433[("haqi-postgres :5433\nDB: haqi_dev\nVolume: haqi_pgdata")]
        MLF["haqi-mlflow-1 :5000\nVolume: haqi_mlflow_data"]
    end

    Uvicorn -->|"psycopg2 :5432"| PG5432
    Uvicorn -.->|"psycopg2 :5433"| PG5433
    Uvicorn -.->|"HTTP :5000"| MLF
```

---

## المخطط 3 — تسلسل الطلب والاستجابة الرئيسي (Main Request/Response Sequence)

```mermaid
sequenceDiagram
    participant U as المواطن (Browser)
    participant FE as Vite / React Frontend
    participant BE as FastAPI (/api/v1/chat)
    participant DB as PostgreSQL + pgvector
    participant OL as Ollama (qwen3.5:2b-q4_K_M)

    U->>FE: كتابة سؤال عربي والضغط على إرسال
    FE->>BE: POST /api/v1/chat (Cookie + Origin)
    BE->>DB: التحقق من الجلسة أو إصدار هوية مجهولة
    BE->>BE: Arabic NLP + استخراج النية + سياق المتابعة
    BE->>DB: استرجاع المقاطع الموثقة فقط (BM25 + pgvector E5)
    BE->>BE: التحقق من هوية الجهة الرسمية وعتبة الصلة
    alt أدلة كافية وموثقة
        BE->>OL: POST /api/chat (num_ctx=4096, think=false)
        OL-->>BE: إجابة عربية مع استشهادات [E1], [E2]
        BE->>BE: فحص [E#] لكل جملة + التحقق العربي والرقمي
        alt نجح التحقق الصارم
            BE->>DB: تسجيل الرسالة بحالة generation.status=generated
            BE-->>FE: إجابة LLM موثقة + استشهادات رسمية
        else رُفضت إجابة LLM
            BE->>DB: تسجيل الرفض والرجوع للبديل الحتمي الموثق
            BE-->>FE: إرشاد حتمي موثق + استشهاد رسمي
        end
    else خارج النطاق أو أدلة غير كافية
        BE->>DB: تسجيل decision_type=safe_abstention
        BE-->>FE: امتناع آمن (0 استشهادات)
    end
    FE-->>U: عرض الإجابة والروابط الرسمية بواجهة RTL
```

---

## المخطط 4 — دورة حياة استيعاب المصادر الرسمية (Source Ingestion Lifecycle)

```mermaid
flowchart LR
    A["1. Register Authority\nPOST /api/v1/authorities"] --> B["2. Register Document\nPOST /api/v1/documents\n(pending_review)"]
    B --> C["3. Secure HTTPS Fetch\nPOST /documents/{code}/ingest\n(SSRF & Domain Guard)"]
    C --> D["4. Extract & Clean\nHTML / PDF + Arabic Cleaner"]
    D --> E["5. Dual Fingerprints\nraw_response_sha256\nextracted_content_sha256"]
    E --> F["6. Chunk & Infer Intent\nDeterministic Chunk IDs"]
    F --> G["7. Optional E5 Embeddings\ndocument_embeddings (pgvector)"]
    G --> H["8. Review Package Inspection\nGET /review-package"]
    H --> I{"9. Explicit Review\nPOST /reviews"}
    I -->|"verified + matching SHA-256"| J["Eligible for Active RAG"]
    I -->|"rejected / outdated / content changed"| K["Excluded from Active RAG"]
```

---

## جدول المنافذ والعناوين الشبكية الفعلية (Network Ports & Endpoints)

| الخدمة | العنوان المحلي | المنفذ | بيئة التشغيل | ملاحظات أمنية |
|---|---|---:|---|---|
| Frontend (Vite) | `http://localhost:5173` | `5173` | Windows Native | يوجّه `/api/v1` إلى `127.0.0.1:8000` |
| Backend (FastAPI) | `http://127.0.0.1:8000` | `8000` | Windows Native | مربوط بـ loopback فقط |
| Ollama Local LLM | `http://127.0.0.1:11434` | `11434` | Windows Native | غير مكشوف خارجياً مطلقاً |
| PostgreSQL (Compose) | `127.0.0.1:5432` | `5432` | Docker (`haqi-postgres-1`) | يحمل `haqi` و `haqi_acceptance_20261205` |
| PostgreSQL (Dev) | `127.0.0.1:5433` | `5433` | Docker (`haqi-postgres`) | يحمل `haqi_dev` |
| MLflow Tracking | `http://localhost:5000` | `5000` | Docker (`haqi-mlflow-1`) | تخزين تجارب مستقل عن المعرفة |
