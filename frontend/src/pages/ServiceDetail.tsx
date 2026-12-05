import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import Shell from "../components/layout/Shell";
import Badge from "../components/common/Badge";
import { getServiceDetails } from "../services/api";
import { useSavedServices } from "../utils/savedServices";
import { verificationLabels } from "../utils/sourceVerification";
import type { ApiProcedure } from "../types/api";

const subtypeNames: Record<string, string> = {
  first_time: "إصدار لأول مرة",
  renewal: "تجديد",
  replacement: "بدل فاقد أو تالف",
  general: "الإجراء العام",
};

function ServiceDetail() {
  const { id } = useParams();
  const [params, setParams] = useSearchParams();
  const { savedServices, toggleSavedService } = useSavedServices();
  const [saveError, setSaveError] = useState(false);

  const [procedures, setProcedures] = useState<ApiProcedure[]>([]);
  const [checklist, setChecklist] = useState<{ chunkId: string; indices: number[] }>();
  const [shareStatus, setShareStatus] = useState<{ chunkId: string; copied: boolean }>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    async function loadDetails() {
      try {
        setLoading(true);
        setError("");

        const response = id ? await getServiceDetails(id, controller.signal) : null;
        if (controller.signal.aborted) return;

        setProcedures(response?.procedures ?? []);
        setChecklist(undefined);
        setShareStatus(undefined);
      } catch {
        if (!controller.signal.aborted) {
          setError("حصلت مشكلة أثناء تحميل تفاصيل الخدمة. تأكد من الاتصال وحاول مرة تانية.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadDetails();

    return () => controller.abort();
  }, [id, attempt]);

  const procedure = procedures.find((item) => item.chunk_id === params.get("procedure")) ?? procedures[0];
  const checked = checklist && checklist.chunkId === procedure?.chunk_id ? checklist.indices : [];
  const shareUrl = new URL(window.location.pathname, window.location.origin);
  if (procedure) shareUrl.searchParams.set("procedure", procedure.chunk_id);

  function selectProcedure(chunkId: string) {
    const next = new URLSearchParams(params);
    next.set("procedure", chunkId);
    setParams(next, { replace: true });
    setChecklist(undefined);
    setShareStatus(undefined);
  }

  async function copyProcedureLink(chunkId: string) {
    try {
      await navigator.clipboard.writeText(shareUrl.href);
      setShareStatus({ chunkId, copied: true });
    } catch {
      setShareStatus({ chunkId, copied: false });
    }
  }

  if (loading) {
    return (
      <Shell>
        <main className="page wrap">
          <p className="result-count">جاري تحميل تفاصيل الخدمة...</p>
        </main>
      </Shell>
    );
  }

  if (error || !procedure) {
    return (
      <Shell>
        <main className="page wrap">
          <div className="panel">
            <h1>{error ? "تعذّر تحميل الخدمة" : "الخدمة غير موجودة"}</h1>
            <p role={error ? "alert" : undefined}>{error || "ملقيناش تفاصيل للخدمة المطلوبة."}</p>
            <div className="tool-links">
              {error && (
                <button className="outline-btn" type="button" onClick={() => setAttempt((current) => current + 1)}>
                  إعادة المحاولة
                </button>
              )}
              <Link to="/services">العودة لدليل الخدمات</Link>
            </div>
          </div>
        </main>
      </Shell>
    );
  }

  const steps = procedure.steps ?? [];
  const docs = procedure.required_documents ?? [];
  const eligibility = procedure.eligibility_criteria ?? [];

  const serviceName = procedure.service_name_ar;
  const reportUrl = new URL("https://github.com/RipLinux/HAQI/issues/new");
  reportUrl.searchParams.set("title", `مراجعة معلومة — ${serviceName}`);
  reportUrl.searchParams.set("body", `رابط الإجراء: ${shareUrl.href}\nكود المصدر: ${procedure.doc_code || "غير مسجل"}\n\nالمعلومة اللي محتاجة مراجعة:\n\nالمصدر الرسمي البديل (لو متاح):\n`);
  const sourceNote = procedure.verification_status === "verified"
    ? `آخر مراجعة مسجلة ${procedure.reviewed_at || "غير مسجل"}`
    : "راجعي الجهة الرسمية للتأكيد";
  const subtypeName =
    subtypeNames[procedure.sub_type] ?? procedure.sub_type;

  return (
    <Shell>
      <main className="page wrap">
        <div className="breadcrumbs">
          <Link to="/">الرئيسية</Link> /{" "}
          <Link to="/services">دليل الخدمات</Link> /{" "}
          {procedure.service_category}
        </div>

        <div className="detail-heading">
          <Badge>{procedure.service_category}</Badge>
          <h1>{serviceName}</h1>
          <p>{procedure.chunk_text}</p>

          {procedure.verification_status === "verified" ? (
            <Badge kind="verified">{verificationLabels.verified}</Badge>
          ) : (
            <Badge kind="warning">
              {verificationLabels[procedure.verification_status] ?? "حالة المصدر غير معروفة"}
            </Badge>
          )}
          <div className="tool-links">
            <button
              type="button"
              className="outline-btn"
              aria-pressed={savedServices.includes(procedure.service_slug)}
              onClick={() => setSaveError(!toggleSavedService(procedure.service_slug))}
            >
              حفظ الخدمة
            </button>
            <Link to="/services?saved=1">خدماتي المحفوظة</Link>
            {procedure.service_slug === "national-id" && (
              <Link to={`/prepare?${new URLSearchParams({ procedure: procedure.sub_type })}`}>جهّز معاملتك</Link>
            )}
            <button type="button" className="outline-btn" onClick={() => copyProcedureLink(procedure.chunk_id)}>
              نسخ رابط الإجراء
            </button>
          </div>
          {saveError && <p role="alert">المتصفح منع حفظ الخدمة على الجهاز.</p>}
          {shareStatus?.chunkId === procedure.chunk_id && (
            shareStatus.copied
              ? <p role="status">تم نسخ رابط الإجراء.</p>
              : <p role="status">انسخي رابط الإجراء من شريط العنوان بعد اختيار الإجراء، أو افتحي <a href={shareUrl.href}>الرابط المباشر</a>.</p>
          )}
        </div>

        {procedures.length > 1 && (
          <div className="panel">
            <h2>اختار نوع الإجراء</h2>
            <div className="chips">
              {procedures.map((item) => (
                <button
                  type="button"
                  className={procedure.chunk_id === item.chunk_id ? "active" : ""}
                  key={item.chunk_id}
                  aria-pressed={procedure.chunk_id === item.chunk_id}
                  onClick={() => selectProcedure(item.chunk_id)}
                >
                  {subtypeNames[item.sub_type] ?? item.sub_type}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="detail-layout">
          <div className="main-column">
            <div className="panel">
              <h2>عن الخدمة</h2>
              <p>{serviceName}</p>
              {procedures.length > 1 && <p>{subtypeName}</p>}
            </div>

            <div className="panel">
              <h2>الخطوات</h2>

              {steps.length > 0 ? (
                <div className="steps">
                  {steps.map((step, index) => (
                    <div className="step" key={`${index}-${step}`}>
                      <span>{index + 1}</span>
                      <div>
                        <h3>الخطوة {index + 1}</h3>
                        <p>{step}</p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p>لا توجد خطوات مسجلة لهذه الخدمة حاليًا.</p>
              )}
            </div>

            <div className="panel">
              <div className="panel-title">
                <div>
                  <h2>المستندات المطلوبة</h2>
                  <p><a className="text-link" href="#service-source">{sourceNote}</a></p>
                  <small>
                    {checked.length}/{docs.length}
                  </small>
                </div>
                <Badge kind="muted">قائمة مراجعة</Badge>
              </div>

              {docs.length > 0 ? (
                <div className="checklist">
                  {docs.map((document, index) => (
                    <label
                      key={`${index}-${document}`}
                      className={checked.includes(index) ? "checked" : ""}
                    >
                      <input
                        type="checkbox"
                        checked={checked.includes(index)}
                        onChange={(event) => setChecklist({
                          chunkId: procedure.chunk_id,
                          indices: event.target.checked ? [...checked, index] : checked.filter((item) => item !== index),
                        })}
                      />
                      <span>{document}</span>
                    </label>
                  ))}
                </div>
              ) : (
                <p>لا توجد مستندات مسجلة لهذه الخدمة حاليًا.</p>
              )}

              <Link
                className="outline-btn"
                to={`/document-check?${new URLSearchParams({ service: procedure.service_slug, procedure: procedure.sub_type })}`}
                state={{ chunkId: procedure.chunk_id, documents: docs.filter((_, index) => checked.includes(index)) }}
              >
                راجع جاهزية المستندات ←
              </Link>
            </div>

            {eligibility.length > 0 && (
              <div className="panel">
                <h2>شروط الاستحقاق</h2>
                <ul>
                  {eligibility.map((item, index) => (
                    <li key={`${index}-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="panel" id="service-source">
              <h2>المصدر والمعلومات المرجعية</h2>
              <p>
                <b>عنوان المصدر: </b>
                {procedure.doc_title}
              </p>
              <p>
                <b>كود المستند: </b>
                {procedure.doc_code}
              </p>
              <p>
                <b>آخر تحديث: </b>
                {procedure.last_updated || "غير محدد"}
              </p>
              <p>
                <b>آخر مراجعة مسجلة: </b>
                {procedure.reviewed_at || "غير محدد"}
              </p>
              {/^https?:\/\//i.test(procedure.original_url ?? "") && (
                <a
                  className="outline-btn"
                  href={procedure.original_url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  فتح المصدر الأصلي ←
                </a>
              )}
              <div className="tool-links">
                <a href={reportUrl.href} target="_blank" rel="noreferrer">بلّغي عن معلومة قديمة على GitHub</a>
              </div>
              <p>البلاغ علني. اكتبي المعلومة اللي محتاجة مراجعة من غير بيانات شخصية.</p>
            </div>
          </div>

          <aside className="side-column">
            <div className="panel">
              <h3>الجهة المسؤولة</h3>
              <b>{procedure.authority || "غير محددة"}</b>
            </div>

            <div className="panel">
              <h3>المدة المتوقعة</h3>
              <b>{procedure.processing_time || "غير محددة"}</b>
              <p><a className="text-link" href="#service-source">{sourceNote}</a></p>
            </div>

            <div className="panel">
              <h3>الرسوم</h3>
              <b>{procedure.fees_text || "غير محددة"}</b>
              <p><a className="text-link" href="#service-source">{sourceNote}</a></p>
            </div>

            <div className="panel">
              <h3>حالة المستند</h3>
              <b>{procedure.doc_status || "غير محددة"}</b>
            </div>

            <Link
              className="primary-btn full"
              to={"/assistant?q=" + encodeURIComponent("اسأل حقي عن " + serviceName)}
            >
              اسأل حقي عن الخدمة
            </Link>
          </aside>
        </div>

        <p className="disclaimer">
          المعلومات المعروضة إرشادية. يُرجى مراجعة المصدر الرسمي قبل اتخاذ أي إجراء.
        </p>
      </main>
    </Shell>
  );
}

export default ServiceDetail;
