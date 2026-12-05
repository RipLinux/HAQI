import { useEffect, useState } from "react";
import { useLocation, useSearchParams } from "react-router-dom";
import Shell from "../components/layout/Shell";
import { disclaimer } from "../data/services";
import { checkEligibility, getServices } from "../services/api";
import type { ApiService, EligibilityResult } from "../types/api";
import { verificationLabels } from "../utils/sourceVerification";

const idScenarios: Record<string, string> = {
  first_time: "دي أول بطاقة ليا",
  renewal: "بطاقتي محتاجة تجديد",
  replacement: "بطاقتي ضاعت أو اتلفت",
};

export default function DocumentCheck({ journey = false }: { journey?: boolean }) {
  const [params, setParams] = useSearchParams();
  const selectedChecklist = useLocation().state as { chunkId?: string; documents?: string[] } | null;
  const [services, setServices] = useState<ApiService[] | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const options = journey ? services?.filter((item) => item.service_slug === "national-id") : services;
  const selected = options?.find((service) =>
    service.service_slug === (journey ? "national-id" : params.get("service")) && service.sub_type === params.get("procedure")
  );

  useEffect(() => {
    const controller = new AbortController();
    getServices(controller.signal).then((response) => setServices(response.services)).catch(() => {
      if (!controller.signal.aborted) setLoadError(true);
    });
    return () => controller.abort();
  }, [attempt]);

  return (
    <Shell>
      <main className="page wrap narrow">
        <div className="page-intro">
          <h1>{journey ? "جهّز معاملتك" : "فحص المستندات"}</h1>
          <p>{journey
            ? "اختاري موقفك مع بطاقة الرقم القومي، وشوفي الخطوات والورق اللي ناقص قبل التقديم."
            : "اختاري الإجراء وحددي المستندات اللي معاكي عشان تعرفي إيه الناقص قبل التقديم."}</p>
        </div>
        <div className="panel upload-panel">
          {loadError ? (
            <>
              <p role="alert">تعذّر تحميل الإجراءات.</p>
              <button className="outline-btn" onClick={() => {
                setLoadError(false);
                setAttempt((current) => current + 1);
              }}>إعادة المحاولة</button>
            </>
          ) : options == null ? (
            <p role="status">جارٍ تحميل الإجراءات…</p>
          ) : options.length === 0 ? (
            <p>لا توجد إجراءات متاحة للفحص حاليًا.</p>
          ) : (
            <>
              <label className="field-label" htmlFor="procedure">الإجراء</label>
              <select id="procedure" value={selected?.chunk_id ?? ""} onChange={(event) => {
                const service = options.find((item) => item.chunk_id === event.target.value);
                setParams(service ? { service: service.service_slug, procedure: service.sub_type } : {}, { replace: true });
              }}>
                <option value="">اختاري إجراء</option>
                {options.map((service) => (
                  <option key={service.chunk_id} value={service.chunk_id}>{journey ? idScenarios[service.sub_type] ?? service.service_name_ar : service.service_name_ar}</option>
                ))}
              </select>
              {journey && options.length > 1 && (
                <details className="procedure-comparison">
                  <summary>قارني بين إجراءات البطاقة</summary>
                  <div className="procedure-comparison-grid">
                    {options.map((item) => (
                      <article className="result-box" key={item.chunk_id}>
                        <h3>{idScenarios[item.sub_type] ?? item.service_name_ar}</h3>
                        {item.required_documents.length > 0
                          ? <ul>{item.required_documents.map((document) => <li key={document}>{document}</li>)}</ul>
                          : <p>المستندات غير مسجلة.</p>}
                        <p>الرسوم المسجلة: {item.fees_text || "غير محددة"}</p>
                        <p>المدة المسجلة: {item.processing_time || "غير محددة"}</p>
                        <button type="button" className="outline-btn" onClick={() => setParams({ procedure: item.sub_type })}>
                          اختاري الإجراء
                        </button>
                      </article>
                    ))}
                  </div>
                </details>
              )}
              {journey && selected && (
                <section className="result-box">
                  <h2>خطوات الإجراء</h2>
                  {selected.steps.length ? (
                    <ol>{selected.steps.map((step) => <li key={step}>{step}</li>)}</ol>
                  ) : <p>مفيش خطوات مسجلة للإجراء ده حاليًا.</p>}
                  {/^https?:\/\//i.test(selected.source_url) && (
                    <a className="outline-btn" href={selected.source_url} target="_blank" rel="noreferrer">راجعي الجهة الرسمية</a>
                  )}
                </section>
              )}
              {selected && selected.required_documents.length === 0 && (
                <section className="result-box">
                  <h2>راجعي متطلبات الإجراء</h2>
                  <p>مفيش قائمة ورق موثّقة للفحص هنا. راجعي متطلبات الإجراء عند الجهة الرسمية.</p>
                  {/^https?:\/\//i.test(selected.source_url) && (
                    <a className="outline-btn" href={selected.source_url} target="_blank" rel="noreferrer">افتحي المصدر الرسمي</a>
                  )}
                </section>
              )}
              {selected && selected.required_documents.length > 0 && (
                <EligibilityForm
                  key={selected.chunk_id}
                  service={selected}
                  initialDocuments={selectedChecklist?.chunkId === selected.chunk_id ? selectedChecklist.documents : undefined}
                />
              )}
            </>
          )}
        </div>
        <p className="disclaimer">{disclaimer}</p>
      </main>
    </Shell>
  );
}

function EligibilityForm({ service, initialDocuments = [] }: { service: ApiService; initialDocuments?: string[] }) {
  const [documents, setDocuments] = useState(() =>
    service.required_documents.filter((document) => initialDocuments.includes(document))
  );
  const [age, setAge] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);
  const [result, setResult] = useState<EligibilityResult | null>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    setPending(true);
    setError(false);
    setResult(null);
    try {
      setResult(await checkEligibility(service.service_slug, {
        sub_type: service.sub_type,
        age: age === "" ? null : Number(age),
        available_documents: documents,
      }));
    } catch {
      setError(true);
    } finally {
      setPending(false);
    }
  }

  return (
    <form className="eligibility-form" onSubmit={submit}>
      <fieldset disabled={pending}>
        <legend>المستندات اللي معاكي</legend>
        {service.required_documents.length > 0 ? (
          <div className="checklist">
            {service.required_documents.map((document) => (
              <label key={document}>
                <input type="checkbox" checked={documents.includes(document)} onChange={(event) => {
                  setDocuments(event.target.checked ? [...documents, document] : documents.filter((item) => item !== document));
                  setResult(null);
                }} />
                <span>{document}</span>
              </label>
            ))}
          </div>
        ) : <p>لا توجد مستندات مسجلة لهذا الإجراء.</p>}
        <label className="field-label" htmlFor="applicant-age">العمر بالسنوات (اختياري)</label>
        <input id="applicant-age" type="number" min="0" step="1" value={age} onChange={(event) => {
          setAge(event.target.value);
          setResult(null);
        }} />
      </fieldset>
      <button className="primary-btn" disabled={pending}>{pending ? "جارٍ الفحص…" : "راجعي الجاهزية"}</button>
      {error && <p role="alert">تعذّر الفحص. حاولي مرة تانية.</p>}
      {result && (
        <section className="result-box" aria-live="polite">
          <h2>نتيجة مراجعة الجاهزية</h2>
          {result.required_documents.length > 0 && (
            <>
              <label htmlFor="readiness">اكتمال المستندات {result.readiness_percentage}٪</label>
              <progress id="readiness" max="100" value={result.readiness_percentage} />
              {result.missing_documents.length > 0 ? (
                <>
                  <h3>المستندات الناقصة</h3>
                  <ul>{result.missing_documents.map((document) => <li key={document}>{document}</li>)}</ul>
                </>
              ) : <p>كل المستندات المدرجة متوفرة حسب اختياراتك.</p>}
            </>
          )}
          {!result.is_eligible && <p>فيه شرط أهلية غير مستوفى حسب البيانات المدخلة.</p>}
          {result.eligibility_notes.length > 0 && (
            <>
              <h3>ملاحظات الأهلية</h3>
              <ul>{result.eligibility_notes.map((note) => <li key={note}>{note}</li>)}</ul>
            </>
          )}
          {/^https?:\/\//i.test(result.official_reference.original_url) && (
            <a className="outline-btn" href={result.official_reference.original_url} target="_blank" rel="noreferrer">راجعي المصدر</a>
          )}
        </section>
      )}
      {result && result.required_documents.length > 0 && (
        <>
          <button className="outline-btn" type="button" onClick={() => window.print()}>طباعة القائمة أو حفظها PDF</button>
          <section className="print-checklist" aria-label="قائمة تجهيز المستندات">
            <h1>حقي — قائمة تجهيز المستندات</h1>
            <p>{service.service_name_ar}</p>
            <h2>المستندات المتوفرة</h2>
            {result.matched_documents.length > 0
              ? <ul>{result.matched_documents.map((document) => <li key={document}>{document}</li>)}</ul>
              : <p>لم تُحدد مستندات متوفرة.</p>}
            <h2>المستندات الناقصة</h2>
            {result.missing_documents.length > 0
              ? <ul>{result.missing_documents.map((document) => <li key={document}>{document}</li>)}</ul>
              : <p>كل المستندات المدرجة متوفرة حسب اختياراتك.</p>}
            <p>
              {result.official_reference.title} — حالة المراجعة:{" "}
              {verificationLabels[result.official_reference.verification_status]}
              {result.official_reference.reviewed_at
                ? ` — آخر مراجعة مسجلة ${result.official_reference.reviewed_at}`
                : ""}
            </p>
            <p>{disclaimer}</p>
          </section>
        </>
      )}
    </form>
  );
}
