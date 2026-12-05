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
