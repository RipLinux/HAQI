# 08 — دليل الواجهة الأمامية وتجربة المستخدم العربية (Frontend & UI Guide)

المراجع المصدرية: `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/App.tsx`, `frontend/src/pages/Assistant.tsx`, `frontend/src/pages/SourceReview.tsx`, `frontend/src/services/api.ts`, `frontend/src/types/api.ts`.

---

## 1. معمارية الواجهة الأمامية (React + TypeScript + Vite)

- **الحزمة التقنية:** React + TypeScript + Vite (`frontend/package.json`), توجيه المسارات عبر `react-router-dom ^7.18.7`, اختبارات المتصفح مهيأة بـ `@playwright/test ^1.65.1`.
- **اتجاه النص العربي (Arabic RTL):** الواجهة بالكامل عربية-أول (`dir="rtl"`) مع غلاف موحد `Shell` (`Header` + محتوى الصفحة + `Footer`) في `frontend/src/components/layout/`.
- **الربط مع الـ Backend (`frontend/vite.config.ts` و `frontend/src/services/api.ts`):**
  - افتراضياً تستخدم الواجهة المسار النسبي `/api/v1` (`VITE_API_URL` اختياري).
  - يقوم Vite Proxy بإعادة توجيه `/api/v1/*` إلى `http://127.0.0.1:8000` (`API_PROXY_TARGET`).
  - جميع طلبات المحادثة والجلسات والتقييم تُرسل مع `credentials: "include"` لتمرير كوكي الهوية المجهولة `HttpOnly` تلقائياً.

---

## 2. خريطة المسارات والصفحات (Route & Component Map)

المصدر: `frontend/src/App.tsx`.

| المسار (Route) | الصفحة (Component) | الوظيفة |
|---|---|---|
| `/` | `Home.tsx` | الصفحة الرئيسية للتعريف بـ «حقي» والانتقال السريع للخدمات أو المساعد. |
| `/assistant` | `Assistant.tsx` | **واجهة محادثة المواطن الرئيسية** المرتبطة بـ `POST /api/v1/chat`. |
| `/services` | `Services.tsx` | دليل الخدمات الحكومية المصفّى والمرتبط بـ `GET /api/v1/services`. |
| `/services/:id` | `ServiceDetail.tsx` | تفاصيل إجراءات ومستندات ورسوم خدمة محددة. |
| `/document-check` و `/prepare` | `DocumentCheck.tsx` | فاحص المستندات والأهلية التفاعلي (`checkEligibility`). |
| `/first-job` | `FirstJob.tsx` | مسار إرشادي مخصص لخدمات أول وظيفة. |
| `/sources` | `Sources.tsx` | صفحة الشفافية واستعراض المصادر الرسمية المسجلة (`GET /api/v1/documents`). |
| `/review` و `/review/:docCode` | `SourceReview.tsx` | **لوحة الإدارة المحمية** لمراجعة المصادر الحكومية ومراقبة واختبار النموذج اللغوي المحلي. |
| `*` | `NotFound.tsx` | صفحة 404. |

---

## 3. تفاصيل صفحة المساعد الذكي (`frontend/src/pages/Assistant.tsx`)

1. **إدارة الجلسة والمحادثة:**
   - تحفظ المحادثة الحالية في `sessionStorage` تحت المفتاح `haqi.assistant.conversation` (`{ id, messages, rated }`) وتسترجعها عند إعادة التحميل.
   - زر بدء محادثة جديدة (`newConversation()`) وزر حذف الجلسة نهائياً (`DELETE /api/v1/sessions/{session_id}`).
2. **تدفق الإرسال والاستجابة:**
   - عند الإرسال (`send()`), تضيف رسالة المواطن فوراً، تفعّل حالة التحميل (`loading = true`)، وتستدعي `sendChat({ question, session_id, service_category: null })`.
   - تعرض الرد النهائي داخل فقاعة المساعد مع بطاقات الاستشهاد الرسمية (عنوان الوثيقة، الجهة، حالة التحقق، ورابط المصدر الرسمي القابل للفتح مثل `moss.gov.eg` أو `moi.gov.eg`).
3. **حالات الامتناع الآمن والأخطاء:**
   - عند عودة `decision_type: "safe_abstention"`، تعرض الواجهة رسالة الامتناع الآمن العربية بوضوح مع **صفر بطاقات استشهاد**.
   - عند فشل الشبكة أو الخادم، تحفظ السؤال في `error` وتسمح للمواطن بإعادة المحاولة دون فقدان النص.

---

## 4. تفاصيل لوحة الإدارة ومراقبة النموذج (`frontend/src/pages/SourceReview.tsx`)

- **المصادقة المحلية:** يدخل المشرف مفتاح `ADMIN_API_KEY` في حقل الإدخال (يُرسل فقط في ترويسة `X-Admin-Key` ولا يُخزّن في الكود أو المستودع).
- **لوحة حالة النموذج اللغوي (Admin LLM Panel):**
  - تستدعي `getAdminLLMStatus(adminKey)` → `GET /api/v1/admin/llm/status` وتعرض بالعربية RTL: وضع التشغيل (`local` / `disabled` / `api`)، المزوّد (`ollama`)، النموذج (`qwen3.5:2b-q4_K_M`)، عنوان الخادم المنقّى، حالة مفتاح API (غير مطلوب في الوضع المحلي)، وملاحظة الخصوصية.
  - زر **«اختبار الاتصال بالنموذج»** يستدعي `POST /api/v1/admin/llm/test-connection` ويعرض نتيجة الاتصال المباشرة وزمن الاستجابة بالمللي ثانية.
- **مراجعة المصادر (`review-package` & `reviews`):**
  - تعرض حزمة المراجعة للوثيقة المختارة (`PILOT-MOSS-1`, `MOI-PASSPORT-2025-V2`, ...) مع بصمة المحتوى والمقاطع المستخرجة ونموذج إرسال قرار المراجعة.

---

## 5. إرشادات إضافة مكوّن أمامي جديد بأمان

1. التزم دائماً بأنواع TypeScript المشتركة في `frontend/src/types/api.ts` وطابقها مع `backend/app/rag_schemas.py`.
2. ضع جميع استدعاءات HTTP داخل `frontend/src/services/api.ts` ولا تكتب عناوين `http://127.0.0.1:8000` صلبة داخل المكونات (استخدم `API_URL`).
3. لا تخزّن أي مفتاح إدارة في `localStorage` أو ملفات `.ts`، ولا تعرضه في DOM أو `console.log`.
4. تأكد دائماً من تمرير `npm run build` (`tsc -b && vite build`) داخل `frontend/` قبل فتح أي Pull Request.
