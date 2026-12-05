import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Shell from "../components/layout/Shell";
import Badge from "../components/common/Badge";
import { disclaimer } from "../data/services";
import { getDocuments } from "../services/api";
import type { OfficialDocument } from "../types/api";
import { verificationLabels } from "../utils/sourceVerification";

export default function Sources() {
  const [documents, setDocuments] = useState<OfficialDocument[] | null>(null);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getDocuments(controller.signal).then(setDocuments).catch(() => {
      if (!controller.signal.aborted) setError(true);
    });
    return () => controller.abort();
  }, [attempt]);

  return (
    <Shell>
      <main className="page wrap">
        <div className="page-intro">
          <h1>المصادر والموثوقية</h1>
          <p>
            راجعي الجهة الناشرة وحالة التحقق لكل مصدر. لا يظهر المصدر على أنه موثّق إلا
            بعد تسجيل مراجعة بشرية ودليلها.
          </p>
        </div>
        <section aria-labelledby="source-register">
          <h2 id="source-register">سجل المصادر</h2>
          {error ? (
            <div className="panel">
              <p role="alert">تعذّر تحميل المصادر.</p>
              <button className="outline-btn" onClick={() => {
                setError(false);
                setAttempt((current) => current + 1);
              }}>إعادة المحاولة</button>
            </div>
          ) : documents === null ? (
            <p role="status">جارٍ تحميل المصادر…</p>
          ) : documents.length === 0 ? (
            <p>لا توجد مصادر مسجلة حاليًا.</p>
          ) : (
            <ul className="source-register">
              {documents.map((document) => (
                <li className="panel" key={document.doc_code}>
                  <Badge kind={document.verification_status === "verified" ? "verified" : "warning"}>
                    {verificationLabels[document.verification_status]}
                  </Badge>
                  <h3>{document.title}</h3>
                  <p>{document.authority} · {document.service_category}</p>
                  <p>آخر مراجعة مسجلة {document.reviewed_at || "غير مسجل"}</p>
                  {document.reviewer_id && <p>المراجع المسجل: {document.reviewer_id}</p>}
                  {document.review_notes && <p>ملاحظات المراجعة: {document.review_notes}</p>}
                  {document.review_evidence_url && (
                    <p>
                      <a href={document.review_evidence_url} target="_blank" rel="noreferrer">
                        دليل المراجعة
                      </a>
                    </p>
                  )}
                  <p>آخر تحديث {document.last_updated || "غير مسجل"} · الإصدار {document.version}</p>
                  <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginTop: "0.75rem" }}>
                    {/^https?:\/\//i.test(document.original_url) && (
                      <a className="outline-btn" href={document.original_url} target="_blank" rel="noreferrer">فتح المصدر الرسمي</a>
                    )}
                    <Link className="outline-btn" to={`/review/${encodeURIComponent(document.doc_code)}`}>
                      مراجعة واعتماد المصدر
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
        <p className="disclaimer">{disclaimer}</p>
      </main>
    </Shell>
  );
}
