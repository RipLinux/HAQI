# HAQI — Human Official Source Review & Approval Checklist

> **تاريخ التحديث:** 2026-12-05 | **السياسة:** لا يُعد أي مصدر معتمداً نهائياً للنشر العام قبل توقيع المراجع البشري المختص (`Final Human Approval`).

## 1. جرد المصادر السبعة المعتمدة مؤقتاً (بانتظار الاعتماد البشري النهائي)

جميع المصادر السبعة التالية تم جلبها عبر HTTPS المقيّد بدومينات `.gov.eg` المسجلة وتحمل حالياً **موافقة تجريبية مؤقتة بمساعدة الذكاء الاصطناعي (`PROVISIONAL AI-ASSISTED APPROVAL`)** لاختبارات القبول المحلية فقط:

| # | `doc_code` | الجهة الحكومية | الرابط الرسمي | آخر تحديث في المصدر | بصمة المحتوى المستخرج (`sha256` — 16 حرفاً) | الحالة الحالية | المطلوب للاعتماد البشري النهائي |
|---|---|---|---|---|---|---|---|
| 1 | `PILOT-MOSS-1` | وزارة التضامن الاجتماعي (`moss.gov.eg`) | `https://www.moss.gov.eg/.../تكافل-وكرامة/` | غير مذكور بالصفحة | `f305961842dd0d0a` | **مؤقت (Provisional)** | مراجعة نص الشروط والمستندات وتأكيد حداثة النسب (80% حضور) وتوقيع المراجع |
| 2 | `MOI-PASSPORT-2025-V2` | وزارة الداخلية — الجوازات (`moi.gov.eg`) | `https://www.moi.gov.eg/passports/home/GetPassport` | غير مذكور بالصفحة | `6903000736096ac9` | **مؤقت (Provisional)** | تأكيد رسوم نموذج 29 وأحدث لائحة جوازات قبل الإطلاق العام |
| 3 | `MOJ-NOTARY-2025-V1` | مركز خدمات مصر — الشهر العقاري (`khadamatmisr.gov.eg`) | `https://www.khadamatmisr.gov.eg/node/37` | `2025-10-05` | `a12e05d26ac75c92` | **مؤقت (Provisional)** | تأكيد قائمة المستندات ومراكز خدمات مصر (مع ملاحظة غياب الرسوم والمدة في المصدر) |
| 4 | `NOSI-INSURANCE-NUMBER-LOOKUP` | الهيئة القومية للتأمين الاجتماعي (`nosi.gov.eg`) | `https://www.nosi.gov.eg/ar/Services/Pages/Info/GetInsuredDetails.aspx` | غير مذكور بالصفحة | `0b5448969a4f44fb` | **مؤقت (Provisional)** | تأكيد خطوات الاستعلام الإلكتروني الـ 6 |
| 5 | `NOSI-INSURANCE-NUMBER-REGISTRATION` | الهيئة القومية للتأمين الاجتماعي (`nosi.gov.eg`) | `https://www.nosi.gov.eg/ar/Services/Pages/Info/تسجيل-رقم-تأمينى.aspx` | غير مذكور بالصفحة | `7f97cc7711d3ae89` | **مؤقت (Provisional)** | تأكيد الخط الساخن `16217` ومتطلب أصل شهادة الميلاد المميكنة |
| 6 | `NOSI-PENSION-PAYMENT-CHANNEL` | الهيئة القومية للتأمين الاجتماعي (`nosi.gov.eg`) | `https://www.nosi.gov.eg/ar/Services/Pages/Info/طلب-تعديل-جهة-صرف-المعاش.aspx` | غير مذكور بالصفحة | `0c7c2beba7db5eaa` | **مؤقت (Provisional)** | تأكيد جهات الصرف المعتمدة ومتطلب موافقة البنك |
| 7 | `NOSI-PENSION-PAYMENT-LOOKUP` | الهيئة القومية للتأمين الاجتماعي (`nosi.gov.eg`) | `https://www.nosi.gov.eg/ar/News/Pages/15-7-2021.aspx` | `2021-07-15` | `5dc4d23d567d4547` | **مؤقت (Provisional)** | تأكيد أن خدمات مصر الرقمية الـ 15 ما زالت فعالة ومحدّثة (الخبر مؤرخ 2021) |

---

## 2. آلية الاعتماد البشري النهائي (Human Sign-Off Procedure)

1. يسجّل المراجع البشري دخوله عبر **Microsoft Entra ID (OIDC)** بدور `HAQI.Reviewer` أو `HAQI.Admin` (أو عبر `/review` محلياً).
2. يفتح حزمة المراجعة عبر `GET /api/v1/documents/{doc_code}/review-package` ويقارن النص المستخرج (`chunks`) وبصمة `extracted_content_sha256` بالمصدر الحكومي المباشر.
3. يرسل قرار الاعتماد عبر `POST /api/v1/documents/{doc_code}/reviews` مرفقاً بـ `expected_content_sha256` (لمنع اعتماد نسخة قديمة عبر `HTTP 409`) و `review_evidence_url` وملاحظات التحقق البشري الصريحة.
4. أي مصدر في حالة `pending_review` أو `rejected` أو `outdated` يُمنع تلقائياً من الظهور في الاسترجاع عبر `_is_verified_active_source` (مُختبَر آلياً).


---

## 3. نتائج التحقيق في الخدمات الخمس المحجوبة أو المقيّدة (2026-12-05)

تم فحص البدائل الحكومية الرسمية (`.gov.eg` فقط) لكل خدمة من الخدمات الخمس دون تجاوز بوابات الدخول أو الاستعانة بمواقع غير رسمية:

| # | الخدمة / السجل | الجهة الحكومية الرسمية | نتيجة فحص البدائل الرسمية (`.gov.eg`) | قرار HAQI |
|---|---|---|---|---|
| 1 | `CSO-NID-2025-V3` (بطاقة الرقم القومي) | قطاع الأحوال المدنية — وزارة الداخلية (`moi.gov.eg`) | `publicservices.moi.gov.eg` يعيد التوجيه لـ Keycloak (`LOGIN_REQUIRED`)؛ `digital.gov.eg` تطبيق JS SPA فارغ (`10` أحرف عربية فقط في HTML الثابت)؛ `sis.gov.eg` و `egypt.gov.eg` يفشلان في التحقق من شهادة TLS | **الحفاظ على الامتناع الآمن (`Safe Abstention`)** |
| 2 | `CSO-CERT-2025-V2` (شهادة الميلاد والوثائق المميكنة) | قطاع الأحوال المدنية — وزارة الداخلية (`moi.gov.eg`) | جميع روابط الأحوال المدنية في `moi.gov.eg/home/directoryservices` هي `javascript:;` ولا يوجد sitemap رسمي | **الحفاظ على الامتناع الآمن (`Safe Abstention`)** |
| 3 | `NOSI-INSURANCE-PERIODS` (مدد الاشتراك التأميني) | الهيئة القومية للتأمين الاجتماعي (`nosi.gov.eg`) | صفحة التعريف فارغة (`Contents`) وصفحة الاستعلام تعيد التوجيه لصفحة خطأ تطلب تسجيل الدخول (`Login.aspx`) | **الحفاظ على الامتناع الآمن (`Safe Abstention`)** |
| 4 | `MOL-EMPLOYMENT-CERTIFICATE-2026` (كعب العمل) | وزارة العمل (`labour.gov.eg`) ووزارة الاتصالات (`mcit.gov.eg`) | `mcit.gov.eg` يفشل بـ `SSLV3_ALERT_HANDSHAKE_FAILURE`؛ `labour.gov.eg` متاح (`HTTP 200`, `3,016` حرفاً) لكنه لا ينشر صفحة إجراءات ثابتة لكعب العمل (الخدمة محولة إلى `digital.gov.eg` JS SPA) | **الحفاظ على الامتناع الآمن (`Safe Abstention`)** |
| 5 | `MOSS-PENSION-2025-V2` | وزارة التضامن الاجتماعي (`moss.gov.eg`) | مكرر لـ `PILOT-MOSS-1` المعتمد مؤقتاً | **يبقى `DUPLICATE_SOURCE` (غير مكرر في الفهرس)** |

---

## 4. تقييم معمارية LLM المحلي مقابل السحابي (2026-12-05)

| المعيار | الافتراضي المحلي (`qwen3.5:2b-q4_K_M` عبر Ollama) | السحابي الاختياري (`Microsoft Foundry Serverless` / OpenAI-compatible عبر `LLM_MODE=api`) |
|---|---|---|
| **التبديل في الكود** | `LLM_MODE=local` (بدون تعديل أي منطق تطبيق) | `LLM_MODE=api` + `LLM_BASE_URL` + `LLM_MODEL` + `LLM_API_KEY` |
| **جودة العربية والاستشهاد `[E#]`** | مقاسة: `4/5` MOSS، `1/2` MOI، `1/1` NOSI-PAY (يرفض `EvidenceValidator` الجمل غير المدعومة بأمان) | عالية جداً (نماذج `Qwen3`/`Qwen2.5-32B` أو `GPT-4o-mini` تحقق التزاماً أعلى بـ `[E#]` وتلخيصاً أدق) |
| **زمن الاستجابة المقاس** | `2.57–5.65s` دافئ (`1.28s` TTFT، `61.17 tok/s` على RTX 3050 4GB) | متوقع `1.0–2.5s` شبكياً من مصر إلى `francecentral`/`westeurope` |
| **التكلفة** | **\$0 / شهر** (بدون إنترنت للاستدلال) | **\$0.60–\$2.00 / شهر** للـ Demo (1,000 سؤال)؛ متوافق مع رصيد `Azure for Students` |
| **الحماية والتتبع في الكود** | `timeout=60s`, `num_ctx=4096`, `think=false`, `max_retries=1`, تتبع `last_token_usage` و `cumulative_token_usage` | نفس الطبقة: `max_retries` (على أخطاء 5xx/429/timeout فقط دون 401/403)، تتبع التوكنات، عزل كامل عن الاسترجاع |
| **القرار الحالي** | **يبقى الافتراضي المحلي** (خفيف ومجاني ومُثبت بالاختبارات) | **جاهز للتفعيل الاختياري** فور موافقة المستخدم دون تفعيل أي استدلال مدفوع الآن |
