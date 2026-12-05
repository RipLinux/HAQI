# 06 — النموذج المحلي ومعالجة العربية والـ RAG والتحقق من الأدلة (LLM, Arabic NLP, RAG & Grounding)

المراجع المصدرية: `backend/app/modules/rag/llm/`, `backend/app/services/nlp_integration.py`, `backend/app/modules/nlp/`, `backend/app/services/retrieval_integration.py`, `backend/app/modules/retrieval/embeddings/embedding_model.py`, `backend/app/modules/rag/prompt_builder.py`, `backend/app/modules/rag/evidence_validator.py`, `backend/app/services/evidence_validator.py`, `backend/app/services/rag_service.py`.

---

## 1. طبقة النموذج اللغوي المحلي (LLM Layer)

يدعم `create_llm_provider()` (`backend/app/modules/rag/llm/openai_provider.py`) ثلاثة أوضاع صريحة عبر `LLM_MODE` (`backend/app/core/config.py`):

- **`disabled` (الافتراضي):** تشغيل الاسترجاع والبديل الحتمي بدون أي نموذج لغوي.
- **`local` (الوضع المعتمد للـ MVP):** يُنشئ `OllamaLocalProvider` (`backend/app/modules/rag/llm/openai_compatible.py`) للنموذج **`qwen3.5:2b-q4_K_M`** على `http://127.0.0.1:11434`.
  - **لا يتطلب مفتاح API** (`LLM_API_KEY` فارغ).
  - **لا يرجع أبداً لـ API خارجي** عند الفشل أو انتهاء المهلة (`LLMTimeoutError` / `LLMConnectionError`).
  - يستخدم مسار Ollama الأصلي `POST /api/chat` مع `stream: false` و `options: {"num_ctx": 4096, "num_predict": 512, "temperature": 0.1}` و `think: false` لنماذج `qwen3*` و `deepseek-r1*` لمنع استهلاك الميزانية داخل التفكير المخفي (`thinking`) أو تحميل سياق `262,144` الافتراضي.
  - إذا عاد `message.content` فارغاً (حتى لو كان `thinking` ممتلئاً) يرفع `LLMProviderError` ولا يعرض التفكير الداخلي للمواطن أبداً.
- **`api` (اختياري):** يُنشئ `OpenAICompatibleAPIProvider` فقط عند التعيين الصريح لـ `LLM_BASE_URL` و `LLM_MODEL` و `LLM_API_KEY` (لا يرسل حقول Ollama الخاصة مثل `think` أو `num_ctx`).

### مخطط اختيار مزود LLM (LLM Provider Selection)

```mermaid
flowchart TD
    Start["create_llm_provider()"] --> Mode{"LLM_MODE"}
    Mode -->|"disabled"| NoneP["Return None (Deterministic Fallback Only)"]
    Mode -->|"local"| Local["OllamaLocalProvider\nPOST /api/chat (num_ctx=4096, think=false)\nNo API Key, No External Fallback"]
    Mode -->|"api"| ApiCheck{"Base URL + Model + API Key?"}
    ApiCheck -->|"Valid"| Ext["OpenAICompatibleAPIProvider\nPOST /chat/completions + Bearer Token"]
    ApiCheck -->|"Missing"| Err["Raise LLMConfigurationError"]
```

---

## 2. معالجة اللغة العربية (Arabic NLP & Conversational Follow-ups)

- **التطبيع واللهجة (`backend/app/modules/nlp/normalizer.py`, `dialect.py`):** توحيد أشكال الألف والتاء المربوطة، إزالة التشكيل والتطويل، وتحويل عبارات العامية المصرية إلى فصحى قياسية.
- **استخراج الكيانات والنية (`extractor.py`, `nlp_integration.py`):**
  - يدعم مصطلحات تكافل وكرامة (`تكافل وكرامة`, `الدعم النقدي المشروط`, `برنامج كرامة`, `معاش كرامة`, `كارت كرامة`, `كرامة`, `تكافل`) → نية `social_pension_support`.
  - يدعم جواز السفر (`جواز السفر المصري المميكن`, `جواز السفر`) → `passport_service`، والبطاقة الشخصية → `national_id_application`، وغيرها.
- **سياق المتابعة المحمي (`ArabicNLPService.analyze_query()`):** يرث `last_intent` في نفس الجلسة للأسئلة اللاحقة (مثل «ما هي نسبة حضور الأطفال في المدارس المطلوبة؟» أو «ما هي موانع الاستبعاد المتعلقة بالتعليم الخاص والسفر؟») **بشرط** ألا يذكر السؤال خدمة أخرى (`not services`) وألا يكون خارج النطاق (`not is_out_of_scope`) وألا يكون استشارة قانونية (`not is_legal`).
- **رصد خارج النطاق والفتاوى القانونية:** أسئلة مثل «تجديد رخصة القيادة الخاصة» تُوسم `is_out_of_scope=True` وتتحول فوراً إلى الامتناع الآمن (`safe_abstention`) حتى لو جاءت بعد محادثة تكافل وكرامة.

---

## 3. الاسترجاع الهجين (BM25 + Multilingual E5 Small + RRF)

في `HybridRetrievalService` (`backend/app/services/retrieval_integration.py`):

1. **تصفية المصادر الموثقة أولاً (`_is_verified_active_source`):** قبل أي حساب درجات، يُستبعد أي مقطع غير `verified` أو لجهة غير نشطة أو ببصمة قديمة.
2. **BM25 (`k1=1.5, b=0.75`):** يحسب الدرجة المعجمية بعد تطبيع النص العربي.
3. **البحث الدلالي الاختياري (`RETRIEVAL_MODE=hybrid` + `EMBEDDING_MODEL_ID=intfloat/multilingual-e5-small`):**
   - `SentenceTransformerProvider` (`embedding_model.py`) يضيف تلقائياً البادئة `"passage: "` للوثائق و `"query: "` للاستعلامات مع تطبيع L2 (`normalize_embeddings=True`) وتشغيل محلي بدون إنترنت (`local_files_only=True`, `device="cpu"`).
   - يستعلم من جدول `document_embeddings` عبر مسافة جيب التمام في `pgvector`، ويرجع بأمان إلى BM25 إذا كان المحرك غير PostgreSQL.
4. **الدمج وإعادة الترتيب:** يدمج القائمتين عبر `reciprocal_rank_fusion(..., fusion_constant=60)`، ثم يطبّق تعديل محاذاة النية (`_cross_encoder_rerank`)، ويمرر `top_k=3` في وضع `hybrid` (أو `top_k=5` في `bm25`) إلى `ContextBuilder(max_chunks=8)`.

---

## 4. بناء الموجه والتحقق من الاستشهادات والأدلة (Prompting, Citations & Grounding)

- **`PromptBuilder` (`backend/app/modules/rag/prompt_builder.py`):** يعزل النص المسترجع داخل JSON كـ «بيانات مرجعية غير موثوقة» لمنع حقن الأوامر (Prompt Injection)، ويأمر النموذج بالإجابة في جملتين مباشرتين مع وضع `[E1]`/`[E2]` لكل جملة، والامتناع عند عدم كفاية الدليل.
- **بوابة التحقق الثنائية (لا تُخفّض عتباتها أبداً):**
  1. **`ModularEvidenceValidator` (`backend/app/modules/rag/evidence_validator.py`):** يتحقق من عدم وجود مراجع مشوّهة، ومن أن **كل جملة** تحتوي على `[E#]` صحيح (مع معالجة علامة الترقيم السابقة لـ `. [E1]`)، ومن مطابقة كل `[E#]` للرابط الرسمي في السياق.
  2. **`EvidenceValidationService.validate_generated_answer()` (`backend/app/services/evidence_validator.py`):**
     - **التحقق الرقمي (`_has_unsupported_numeric_claim`):** يفحص أرقام الرسوم والمدد والنسب المئوية (`%`) والمبالغ (`جنيه`/`آلاف`) والأعمار ضد النص الرسمي للمقاطع المُستشهَد بها فقط (معزولة تماماً عن قياسات الأداء الزمنية مثل `retrieval_time_ms` و `total_latency_ms`). أي رقم مختلق يُرفض فوراً.
     - **التحقق العربي المتوازن (`_compute_generated_answer_grounding_score`):** يحتفظ بعتبة `min_grounding_score = 0.55` دون تخفيض، ويطبّق تطبيعاً عربياً محافظاً (`_arabic_grounding_stem`) مع استبعاد حروف الجر والربط الشائعة فقط لقبول التصريفات السليمة (مثل «السادسة» / «6»، «المدرسة» / «مدارس») دون دمج جذور مختلفة المعنى.
- **السلوك عند الرفض:** إذا رُفضت إجابة LLM (`invalid_citations` أو `unsupported_claims`)، يُسجَّل `generation.status = "rejected"` ويعود `rag_service.py` إلى الإرشاد الحتمي الموثق بالمصدر الرسمي دون اختلاق أي معلومة.

### مخطط تدفق التحقق من الاستشهادات والأدلة (Citation & Grounding Validation Flow)

```mermaid
flowchart TD
    Raw["Raw Arabic Answer from Qwen 2B"] --> C1{"All sentences have valid [E#]?\n(ModularEvidenceValidator)"}
    C1 -->|"No"| Rej1["Reject: invalid_citations\nFallback to Verified Deterministic Guidance"]
    C1 -->|"Yes"| C2{"Every [E#] maps to active verified chunk\nwith matching official URL?"}
    C2 -->|"No"| Rej1
    C2 -->|"Yes"| C3{"Any unsupported factual number?\n(Fees / Duration / % / Currency / Age)"}
    C3 -->|"Yes"| Rej2["Reject: unsupported_claims\nFallback to Verified Deterministic Guidance"]
    C3 -->|"No"| C4{"Conservative Arabic grounding\nscore >= 0.55?"}
    C4 -->|"No"| Rej2
    C4 -->|"Yes"| Acc["PASS: generation.status = generated\nReturn Answer + Official Citations"]
```
