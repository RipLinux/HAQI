import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import Shell from "../components/layout/Shell";
import Badge from "../components/common/Badge";
import {
  getAdminDocuments,
  getAdminLLMStatus,
  getDocumentReviewPackage,
  getDocuments,
  ReviewApiError,
  submitSourceReview,
  testAdminLLMConnection,
} from "../services/api";
import type {
  AdminLLMConnectionTest,
  AdminLLMStatus,
  OfficialDocument,
  ReviewPackageResponse,
} from "../types/api";
import { verificationLabels } from "../utils/sourceVerification";

type ReviewDecision = "verified" | "rejected" | "outdated";

const decisionLabels: Record<ReviewDecision, string> = {
  verified: "اعتماد المصدر (verified)",
  rejected: "رفض المصدر (rejected)",
  outdated: "يحتاج تحديث (outdated)",
};

const qualityFlagLabels: Record<string, string> = {
  rtl_reading_order_manual_review:
    "يحتوي المستند على نص عربي يتطلب مراجعة يدوية لترتيب القراءة من اليمين إلى اليسار (RTL) والأرقام وعلامات الترقيم.",
  utf8_replacement_characters:
    "تم رصد محارف استبدال (U+FFFD) قد تشير إلى مشكلة ترميز في النص المستخرج.",
  suspected_ocr:
    "توجد صفحات فارغة قد تتطلب التعرف الضوئي على الحروف (OCR).",
  empty_or_unextractable_pages:
    "توجد صفحات لم يُستخرج منها نص قابل للقراءة.",
  low_extracted_text:
    "حجم النص المستخرج منخفض جدًا ويتطلب التحقق اليدوي من الصفحة الأصلية.",
};

export default function SourceReview() {
  const { docCode } = useParams<{ docCode?: string }>();
  const navigate = useNavigate();

  // Kept strictly in React component memory — never written to localStorage/sessionStorage.
  const [adminKeyInput, setAdminKeyInput] = useState("");
  const [activeAdminKey, setActiveAdminKey] = useState("");

  const [documents, setDocuments] = useState<OfficialDocument[]>([]);
  const [reviewPackage, setReviewPackage] = useState<ReviewPackageResponse | null>(null);
  const [llmStatus, setLlmStatus] = useState<AdminLLMStatus | null>(null);
  const [llmTestResult, setLlmTestResult] = useState<AdminLLMConnectionTest | null>(null);
  const [testingLlm, setTestingLlm] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [conflictError, setConflictError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // Confirmation panel state
  const [pendingDecision, setPendingDecision] = useState<ReviewDecision | null>(null);
  const [reviewerId, setReviewerId] = useState("");
  const [evidenceUrl, setEvidenceUrl] = useState("");
  const [reviewNotes, setReviewNotes] = useState("");
  const [confirmedChecked, setConfirmedChecked] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const selectedDocCode = docCode || "PILOT-MOSS-1";

  useEffect(() => {
    const controller = new AbortController();
    getDocuments(controller.signal)
      .then((list) => setDocuments(list))
      .catch(() => {});
    return () => controller.abort();
  }, []);

  const loadPackage = useCallback(
    async (code: string, key: string) => {
      if (!key.trim()) return;
      setLoading(true);
      setErrorMessage(null);
      setConflictError(null);
      try {
        const [pkg, status, adminDocs] = await Promise.all([
          getDocumentReviewPackage(code, key.trim()),
          getAdminLLMStatus(key.trim()).catch(() => null),
          getAdminDocuments(key.trim()).catch(() => null),
        ]);
        if (adminDocs && adminDocs.length > 0) {
          setDocuments(adminDocs);
        }
        setReviewPackage(pkg);
        setLlmStatus(status);
        setLlmTestResult(null);
        setEvidenceUrl(pkg.document.original_url || "");
        setPendingDecision(null);
        setConfirmedChecked(false);
      } catch (err) {
        setReviewPackage(null);
        if (err instanceof ReviewApiError && err.status === 401) {
          setErrorMessage("مفتاح الإدارة غير صحيح. يرجى التحقق وإعادة المحاولة.");
        } else if (err instanceof ReviewApiError && err.status === 404) {
          setErrorMessage(`لم يتم العثور على المستند (${code}) في قاعدة البيانات.`);
        } else if (err instanceof Error) {
          setErrorMessage(err.message);
        } else {
          setErrorMessage("تعذّر تحميل حزمة المراجعة.");
        }
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (activeAdminKey && selectedDocCode) {
      void loadPackage(selectedDocCode, activeAdminKey);
    }
  }, [activeAdminKey, selectedDocCode, loadPackage]);

  const handleUnlock = (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = adminKeyInput.trim();
    if (!trimmed) {
      setErrorMessage("يرجى إدخال مفتاح الإدارة أولًا.");
      return;
    }
    setActiveAdminKey(trimmed);
  };

  const handleClearKey = () => {
    setAdminKeyInput("");
    setActiveAdminKey("");
    setReviewPackage(null);
    setLlmStatus(null);
    setLlmTestResult(null);
    setPendingDecision(null);
    setSuccessMessage(null);
    setErrorMessage(null);
    setConflictError(null);
  };

  const startDecision = (decision: ReviewDecision) => {
    setSuccessMessage(null);
    setConflictError(null);
    setErrorMessage(null);
    setPendingDecision(decision);
    setConfirmedChecked(false);
    if (reviewPackage && !evidenceUrl) {
      setEvidenceUrl(reviewPackage.document.original_url || "");
    }
  };

  const handleConfirmSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!reviewPackage || !pendingDecision) return;
    if (!reviewerId.trim()) {
      setErrorMessage("يرجى إدخال معرّف المراجع (تسمية التدقيق).");
      return;
    }
    if (!reviewNotes.trim()) {
      setErrorMessage("ملاحظات المراجعة مطلوبة قبل تسجيل القرار.");
      return;
    }
    if (pendingDecision === "verified" && !evidenceUrl.trim()) {
      setErrorMessage("رابط الدليل الرسمي مطلوب عند اعتماد المصدر.");
      return;
    }
    if (!confirmedChecked) {
      setErrorMessage("يرجى تأكيد أنك قارنت النص المستخرج بالصفحة الحكومية الرسمية.");
      return;
    }

    const expectedSha =
      reviewPackage.document.extracted_content_sha256 ||
      reviewPackage.document.content_sha256 ||
      null;

    setSubmitting(true);
    setErrorMessage(null);
    setConflictError(null);
    setSuccessMessage(null);
    try {
      const updated = await submitSourceReview(
        reviewPackage.document.doc_code,
        activeAdminKey,
        {
          verification_status: pendingDecision,
          reviewer_id: reviewerId.trim(),
          review_evidence_url: evidenceUrl.trim() || null,
          review_notes: reviewNotes.trim(),
          expected_content_sha256: expectedSha,
        }
      );
      setSuccessMessage(
        `تم تسجيل قرار المراجعة بنجاح: ${verificationLabels[updated.verification_status]} (${updated.verification_status}).`
      );
      setPendingDecision(null);
      setConfirmedChecked(false);
      setReviewNotes("");
      await loadPackage(reviewPackage.document.doc_code, activeAdminKey);
    } catch (err) {
      if (err instanceof ReviewApiError && err.status === 409) {
        setConflictError(
          "تغيّرت بصمة محتوى المستند منذ عرضه على الشاشة (HTTP 409 Conflict). لم يتم حفظ القرار؛ يرجى إعادة تحميل المستند ومراجعة النص المحدّث أولًا."
        );
      } else if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("تعذّر حفظ قرار المراجعة.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleTestLlmConnection = async () => {
    if (!activeAdminKey) return;
    setTestingLlm(true);
    try {
      const result = await testAdminLLMConnection(activeAdminKey);
      setLlmTestResult(result);
    } catch (err) {
      setLlmTestResult({
        mode: llmStatus?.mode || "disabled",
        reachable: false,
        model_available: null,
        available_models_count: 0,
        latency_ms: null,
        error_code: "request_error",
        message: err instanceof Error ? err.message : "تعذّر اختبار الاتصال.",
      });
    } finally {
      setTestingLlm(false);
    }
  };

  const doc = reviewPackage?.document;
  const quality = doc?.extraction_quality || {};
  const flags = quality.quality_flags || [];
  const activeFingerprint = doc?.extracted_content_sha256 || doc?.content_sha256 || "غير متوفر";

  return (
    <Shell>
      <main className="page wrap" dir="rtl">
        <div className="page-intro">
          <h1>مراجعة واعتماد المصادر الحكومية</h1>
          <p>
            تتيح هذه الشاشة لمالك المشروع مقارنة النص المستخرج من المصدر الحكومي الرسمي
            مع الصفحة الأصلية ثم تسجيل قرار بشري صريح بالاعتماد أو الرفض أو الحاجة للتحديث.
          </p>
        </div>

        {/* Document selector */}
        {documents.length > 0 && (
          <section className="panel" style={{ marginBottom: "1rem" }}>
            <label htmlFor="doc-selector" style={{ display: "block", fontWeight: 700, marginBottom: "0.5rem" }}>
              اختر المستند للمراجعة:
            </label>
            <select
              id="doc-selector"
              value={selectedDocCode}
              onChange={(e) => navigate(`/review/${encodeURIComponent(e.target.value)}`)}
              style={{ width: "100%", maxWidth: "36rem", padding: "0.5rem" }}
            >
              {documents.map((item) => (
                <option key={item.doc_code} value={item.doc_code}>
                  {item.doc_code} — {item.title} ({verificationLabels[item.verification_status]})
                </option>
              ))}
            </select>
          </section>
        )}

        {/* Admin credential entry (Entra ID Bearer JWT in production or X-Admin-Key in local dev; in-memory only) */}
        <section className="panel" style={{ marginBottom: "1.25rem" }}>
          <h2 style={{ marginTop: 0 }}>حماية جلسة المراجعة والإدارة</h2>
          <p style={{ marginBottom: "0.75rem" }}>
            في بيئة الإنتاج على Microsoft Azure، أدخل رمز الوصول <strong>Microsoft Entra ID Bearer JWT</strong>{" "}
            (للأدوار <code>HAQI.Admin</code> أو <code>HAQI.Reviewer</code>). وفي التطوير المحلي،
            أدخل مفتاح الإدارة المحلي (<code>X-Admin-Key</code>). يُحتفظ ببيان الاعتماد في ذاكرة الصفحة فقط ولا يُحفظ في المتصفح.
          </p>
          <form onSubmit={handleUnlock} style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "center" }}>
            <input
              type="password"
              aria-label="رمز Entra ID Bearer أو مفتاح الإدارة المحلي"
              placeholder="أدخل Entra ID Bearer JWT (إنتاج) أو مفتاح الإدارة المحلي..."
              value={adminKeyInput}
              onChange={(e) => setAdminKeyInput(e.target.value)}
              autoComplete="off"
              style={{ flex: "1 1 18rem", padding: "0.55rem 0.75rem" }}
            />
            <button type="submit" className="outline-btn">
              {activeAdminKey ? "إعادة تحميل المستند" : "فتح صفحة المراجعة"}
            </button>
            {activeAdminKey && (
              <button type="button" className="outline-btn" onClick={handleClearKey}>
                مسح الجلسة وإغلاق المراجعة
              </button>
            )}
          </form>
        </section>

        {errorMessage && (
          <div className="panel" role="alert" style={{ borderColor: "#b91c1c", marginBottom: "1rem" }}>
            <strong>تنبيه:</strong> {errorMessage}
          </div>
        )}

        {conflictError && (
          <div className="panel" role="alert" style={{ borderColor: "#b91c1c", marginBottom: "1rem" }}>
            <p><strong>تعارض بصمة المحتوى (HTTP 409):</strong> {conflictError}</p>
            <button
              type="button"
              className="outline-btn"
              onClick={() => void loadPackage(selectedDocCode, activeAdminKey)}
            >
              إعادة تحميل النسخة الحالية
            </button>
          </div>
        )}

        {successMessage && (
          <div className="panel" role="status" style={{ borderColor: "#15803d", marginBottom: "1rem" }}>
            <strong>تم التسجيل:</strong> {successMessage}
          </div>
        )}

        {loading && <p role="status">جارٍ تحميل حزمة المراجعة…</p>}

        {llmStatus && (
          <section className="panel" style={{ marginBottom: "1.25rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
              <h2 style={{ margin: 0 }}>حالة وإعدادات النموذج اللغوي (LLM)</h2>
              <Badge kind={llmStatus.mode === "local" ? "verified" : "warning"}>
                الوضع: {llmStatus.mode === "local" ? "محلي (Ollama)" : llmStatus.mode === "api" ? "واجهة API خارجية" : "معطّل (استرجاع حتمي فقط)"}
              </Badge>
            </div>
            <p style={{ marginTop: "0.5rem" }}>
              <strong>المزوّد:</strong> <code>{llmStatus.provider_id}</code> ·{" "}
              <strong>النموذج:</strong> <code>{llmStatus.model_id || "غير محدد"}</code> ·{" "}
              <strong>الخادم:</strong> <code>{llmStatus.base_url || "غير محدد"}</code>
            </p>
            <p style={{ fontSize: "0.9rem" }}>
              <strong>مهلة الطلب:</strong> {llmStatus.timeout_seconds} ثانية ·{" "}
              <strong>الحد الأقصى للرموز:</strong> {llmStatus.max_output_tokens} ·{" "}
              <strong>طول السياق:</strong> {llmStatus.context_length} ·{" "}
              <strong>مفتاح API الخارجي:</strong> {llmStatus.api_key_configured ? "مُعدّ في الخادم (مخفي للأمان)" : "غير مُعدّ"}
            </p>
            <p style={{ fontSize: "0.9rem" }}>
              <strong>نموذج التضمين (Embedding — منفصل عن LLM):</strong>{" "}
              <code>{llmStatus.embedding_model_id || "غير مُعدّ (يعمل البحث بالكلمات المفتاحية BM25)"}</code>
            </p>
            <p style={{ fontSize: "0.85rem", opacity: 0.85 }}>
              {llmStatus.privacy_note} يتم تبديل الوضع (<code>LLM_MODE=local</code> أو <code>LLM_MODE=api</code>) عبر متغيرات بيئة الخادم فقط حفاظًا على سرية المفاتيح.
            </p>
            <button
              type="button"
              className="outline-btn"
              onClick={() => void handleTestLlmConnection()}
              disabled={testingLlm}
            >
              {testingLlm ? "جارٍ اختبار الاتصال…" : "اختبار الاتصال بالنموذج"}
            </button>
            {llmTestResult && (
              <div style={{ marginTop: "0.75rem", padding: "0.65rem", border: "1px solid #d1d5db", borderRadius: "6px" }}>
                <strong>نتيجة الاختبار:</strong>{" "}
                {llmTestResult.reachable ? "متصل" : "غير متصل"} ·{" "}
                توافر النموذج:{" "}
                {llmTestResult.model_available === true
                  ? "متاح"
                  : llmTestResult.model_available === false
                    ? "غير مثبّت على الخادم"
                    : "غير محدد"}
                {llmTestResult.latency_ms !== null && <> · زمن الاستجابة: {llmTestResult.latency_ms} مللي ثانية</>}
                <div style={{ fontSize: "0.9rem", marginTop: "0.25rem" }}>{llmTestResult.message}</div>
              </div>
            )}
          </section>
        )}

        {reviewPackage && doc && (
          <>
            {/* Metadata & provenance panel */}
            <section className="panel" style={{ marginBottom: "1.25rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
                <Badge kind={doc.verification_status === "verified" ? "verified" : "warning"}>
                  الحالة الحالية: {verificationLabels[doc.verification_status]} ({doc.verification_status})
                </Badge>
                <span style={{ fontSize: "0.9rem" }}>رمز المستند: <code>{doc.doc_code}</code></span>
              </div>

              <h2 style={{ marginTop: "0.75rem" }}>{doc.title}</h2>
              <p><strong>الجهة الناشرة:</strong> {doc.authority}</p>
              <p>
                <strong>الرابط الرسمي المسجّل:</strong>{" "}
                {/^https?:\/\//i.test(doc.original_url) ? (
                  <a href={doc.original_url} target="_blank" rel="noreferrer">
                    فتح الصفحة الحكومية الأصلية في تبويب جديد ↗
                  </a>
                ) : (
                  doc.original_url
                )}
              </p>
              {quality.fetch_final_url && quality.fetch_final_url !== doc.original_url && (
                <p style={{ fontSize: "0.9rem", wordBreak: "break-all" }}>
                  <strong>الرابط النهائي بعد إعادة التوجيه:</strong>{" "}
                  <a href={quality.fetch_final_url} target="_blank" rel="noreferrer">
                    {quality.fetch_final_url}
                  </a>
                </p>
              )}
              <p style={{ wordBreak: "break-all" }}>
                <strong>بصمة النص المستخرج (<code>extracted_content_sha256</code>):</strong>{" "}
                <code>{activeFingerprint}</code>
              </p>
              {doc.raw_response_sha256 && (
                <p style={{ fontSize: "0.85rem", wordBreak: "break-all" }}>
                  <strong>بصمة الاستجابة الخام للتدقيق (<code>raw_response_sha256</code>):</strong>{" "}
                  <code>{doc.raw_response_sha256}</code>
                </p>
              )}
              <p>
                <strong>تاريخ النشر:</strong> {doc.publication_date || "غير مذكور في الصفحة الرسمية"} ·{" "}
                <strong>آخر تحديث:</strong> {doc.last_updated || "غير مذكور في الصفحة الرسمية"} ·{" "}
                <strong>الإصدار:</strong> {doc.version || "unreported"}
              </p>
            </section>

            {/* Warnings panel */}
            <section className="panel" style={{ marginBottom: "1.25rem", borderColor: "#b45309" }}>
              <h3 style={{ marginTop: 0 }}>تحذيرات جودة الاستخراج والمراجعة اليدوية</h3>
              <ul>
                {(!doc.publication_date || !doc.last_updated) && (
                  <li>
                    <strong>تواريخ غير مذكورة:</strong> الصفحة الرسمية لا تتضمن تاريخ نشر أو تاريخ آخر تحديث؛
                    يرجى التأكد من أن الشروط والمبالغ المذكورة ما زالت سارية حاليًا.
                  </li>
                )}
                {quality.reading_order_review_required && (
                  <li>
                    <strong>مراجعة ترتيب القراءة العربي (RTL):</strong> يرجى مقارنة الأرقام والنطاقات
                    (مثل <code>18: 26 سنه</code> و<code>&quot;1800 جنية&quot;</code>) وعلامات القوائم الحرفية
                    (مثل <code>ه</code> و<code>و</code>) مع الصفحة الأصلية.
                  </li>
                )}
                {flags.map((flag) => (
                  <li key={flag}>
                    <code>{flag}</code>: {qualityFlagLabels[flag] || "يتطلب مراجعة يدوية."}
                  </li>
                ))}
                <li>
                  <strong>إحصائيات الاستخراج:</strong> {quality.page_count ?? 1} صفحة ·{" "}
                  {quality.character_count ?? 0} حرفًا ({quality.arabic_character_count ?? 0} حرفًا عربيًا) ·{" "}
                  محارف استبدال: {quality.replacement_character_count ?? 0} ·{" "}
                  عدد الأجزاء الحالية: {reviewPackage.chunks.length}
                </li>
              </ul>
            </section>

            {/* All chunks in reading order */}
            <section style={{ marginBottom: "1.5rem" }}>
              <h2>الأجزاء المستخرجة بترتيب القراءة ({reviewPackage.chunks.length} أجزاء)</h2>
              {reviewPackage.chunks.length === 0 ? (
                <div className="panel">
                  <p>لا توجد أجزاء نصية مستخرجة لهذا المستند.</p>
                </div>
              ) : (
                reviewPackage.chunks.map((chunk, index) => (
                  <article className="panel" key={chunk.chunk_id} style={{ marginBottom: "0.9rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", fontSize: "0.85rem", marginBottom: "0.5rem" }}>
                      <strong>الجزء {index + 1} من {reviewPackage.chunks.length}</strong>
                      <span>
                        رقم الصفحة: {chunk.page_number ?? "صفحة HTML واحدة"} · المعرّف:{" "}
                        <code>{chunk.chunk_id.slice(0, 12)}…</code>
                      </span>
                    </div>
                    <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.85, margin: 0 }}>
                      {chunk.chunk_text}
                    </p>
                  </article>
                ))
              )}
            </section>

            {/* Three explicit review actions */}
            <section className="panel" style={{ marginBottom: "1.25rem" }}>
              <h2 style={{ marginTop: 0 }}>قرار المراجعة البشرية</h2>
              <p>
                بعد مقارنة الأجزاء أعلاه مع الصفحة الحكومية الأصلية، اختر القرار المناسب.
                لن يُسجَّل أي قرار إلا بعد شاشة التأكيد وإدخال ملاحظات المراجعة.
              </p>
              <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                <button type="button" className="outline-btn" onClick={() => startDecision("verified")}>
                  اعتماد المصدر
                </button>
                <button type="button" className="outline-btn" onClick={() => startDecision("rejected")}>
                  رفض المصدر
                </button>
                <button type="button" className="outline-btn" onClick={() => startDecision("outdated")}>
                  يحتاج تحديث
                </button>
              </div>

              {pendingDecision && (
                <form
                  onSubmit={handleConfirmSubmit}
                  style={{ marginTop: "1.25rem", paddingTop: "1rem", borderTop: "1px solid #d1d5db" }}
                >
                  <h3>تأكيد القرار: {decisionLabels[pendingDecision]}</h3>
                  <p style={{ wordBreak: "break-all" }}>
                    <strong>بصمة المحتوى التي سيتم ربط القرار بها:</strong>{" "}
                    <code>{activeFingerprint}</code>
                  </p>
                  <p style={{ fontSize: "0.9rem" }}>
                    <strong>ملاحظة أمنية حول الهوية:</strong> حقل <code>معرّف المراجع</code> هو
                    <strong> تسمية تدقيق غير مصادَق عليها</strong> تُسجَّل عبر مفتاح الإدارة المشترك
                    للتطوير المحلي فقط، ولا يُعدّ تحققًا رسميًا أو مصادقة إنتاجية لهوية الشخص.
                  </p>

                  <div style={{ marginBottom: "0.75rem" }}>
                    <label htmlFor="reviewer-id" style={{ display: "block", fontWeight: 600 }}>
                      معرّف المراجع (تسمية تدقيق غير مصادَق عليها) *
                    </label>
                    <input
                      id="reviewer-id"
                      type="text"
                      required
                      placeholder="مثال: project-owner"
                      value={reviewerId}
                      onChange={(e) => setReviewerId(e.target.value)}
                      style={{ width: "100%", maxWidth: "28rem", padding: "0.5rem" }}
                    />
                  </div>

                  <div style={{ marginBottom: "0.75rem" }}>
                    <label htmlFor="evidence-url" style={{ display: "block", fontWeight: 600 }}>
                      رابط الدليل الرسمي {pendingDecision === "verified" ? "*" : "(اختياري)"}
                    </label>
                    <input
                      id="evidence-url"
                      type="url"
                      required={pendingDecision === "verified"}
                      value={evidenceUrl}
                      onChange={(e) => setEvidenceUrl(e.target.value)}
                      style={{ width: "100%", padding: "0.5rem" }}
                    />
                  </div>

                  <div style={{ marginBottom: "0.75rem" }}>
                    <label htmlFor="review-notes" style={{ display: "block", fontWeight: 600 }}>
                      ملاحظات المراجعة (مطلوبة) *
                    </label>
                    <textarea
                      id="review-notes"
                      required
                      rows={3}
                      placeholder="اكتب ما تم التحقق منه عند مقارنة النص المستخرج بالصفحة الحكومية الأصلية..."
                      value={reviewNotes}
                      onChange={(e) => setReviewNotes(e.target.value)}
                      style={{ width: "100%", padding: "0.5rem" }}
                    />
                  </div>

                  <div style={{ marginBottom: "1rem" }}>
                    <label style={{ display: "flex", gap: "0.5rem", alignItems: "flex-start" }}>
                      <input
                        type="checkbox"
                        checked={confirmedChecked}
                        onChange={(e) => setConfirmedChecked(e.target.checked)}
                      />
                      <span>
                        أؤكد صراحةً أنني راجعت جميع الأجزاء المستخرجة وقارنتها بالصفحة الرسمية
                        للمصدر وببصمة المحتوى المعروضة أعلاه قبل تسجيل القرار.
                      </span>
                    </label>
                  </div>

                  <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                    <button type="submit" className="outline-btn" disabled={submitting}>
                      {submitting ? "جارٍ تسجيل القرار…" : `تأكيد وتسجيل: ${decisionLabels[pendingDecision]}`}
                    </button>
                    <button
                      type="button"
                      className="outline-btn"
                      onClick={() => {
                        setPendingDecision(null);
                        setConfirmedChecked(false);
                      }}
                    >
                      إلغاء
                    </button>
                  </div>
                </form>
              )}
            </section>

            {/* Review audit history */}
            <section className="panel" style={{ marginBottom: "1.25rem" }}>
              <h3 style={{ marginTop: 0 }}>سجل قرارات المراجعة المسجّلة</h3>
              {reviewPackage.review_history.length === 0 ? (
                <p>لا توجد قرارات مراجعة مسجلة حتى الآن — المصدر ما زال قيد المراجعة (<code>pending_review</code>).</p>
              ) : (
                <ul>
                  {reviewPackage.review_history.map((item) => (
                    <li key={item.id} style={{ marginBottom: "0.5rem" }}>
                      <strong>{verificationLabels[item.verification_status]}</strong> ({item.verification_status}) —{" "}
                      المراجع (تسمية تدقيق): <code>{item.reviewer_id}</code> —{" "}
                      التوقيت: {item.reviewed_at || "غير مسجل"}
                      {item.review_notes && <> — الملاحظات: {item.review_notes}</>}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </>
        )}

        <p>
          <Link className="outline-btn" to="/sources">العودة إلى سجل المصادر</Link>
        </p>
      </main>
    </Shell>
  );
}
