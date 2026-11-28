import { useEffect, useState } from "react";
import Shell from "../components/layout/Shell";
import Badge from "../components/common/Badge";
import { disclaimer } from "../data/services";
import { getDocuments } from "../services/api";
import type { OfficialDocument } from "../types/api";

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
          <p>راجعي الجهة الناشرة وحالة التحقق وتاريخ المراجعة لكل مصدر مسجل في حقي.</p>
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
                  <Badge kind={document.is_official_verified ? "verified" : "warning"}>
                    {document.is_official_verified ? "مصدر رسمي موثّق" : "بحاجة إلى تحقق"}
                  </Badge>
                  <h3>{document.title}</h3>
                  <p>{document.authority} · {document.service_category}</p>
                  <p>تاريخ التحقق {document.verification_date || "غير مسجل"}</p>
                  <p>آخر تحديث {document.last_updated || "غير مسجل"} · الإصدار {document.version}</p>
                  {/^https?:\/\//i.test(document.original_url) && (
                    <a className="outline-btn" href={document.original_url} target="_blank" rel="noreferrer">فتح المصدر</a>
                  )}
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
