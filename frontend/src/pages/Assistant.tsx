import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Shell from "../components/layout/Shell";
import Badge from "../components/common/Badge";
import { sampleQuestions, disclaimer } from "../data/services";
import { deleteSession, sendChat, submitFeedback } from "../services/api";
import type { ChatResponse } from "../types/api";

type UiMessage = {
  role: "user" | "bot";
  text: string;
  response?: ChatResponse;
};

const conversationKey = "haqi.assistant.conversation";
type SavedConversation = { id: string; messages: UiMessage[]; rated?: boolean };

function readConversation(): SavedConversation | null {
  try {
    const saved = JSON.parse(sessionStorage.getItem(conversationKey) ?? "null");
    return typeof saved?.id === "string" && saved.id && Array.isArray(saved.messages)
      ? saved
      : null;
  } catch {
    return null;
  }
}

function Assistant() {
  const [params] = useSearchParams();

  const [value, setValue] = useState(params.get("q") || "");
  const [conversation, setConversation] = useState(readConversation);
  const [messages, setMessages] = useState<UiMessage[]>(() => conversation?.messages ?? []);
  const sessionId = conversation?.id;
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState<"idle" | "pending" | "saved" | "error">(() => conversation?.rated ? "saved" : "idle");
  const [deleting, setDeleting] = useState(false);
  const [confirmedDelete, setConfirmedDelete] = useState(false);
  const [deleteError, setDeleteError] = useState(false);
  const chatBody = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (chatBody.current) chatBody.current.scrollTop = chatBody.current.scrollHeight;
  }, [messages, loading]);

  useEffect(() => {
    try {
      if (conversation) sessionStorage.setItem(conversationKey, JSON.stringify(conversation));
      else sessionStorage.removeItem(conversationKey);
    } catch {
      // Chat remains usable when the browser blocks storage.
    }
  }, [conversation]);

  const send = async (text = value, retry = false) => {
    if (!text.trim() || loading || deleting) return;

    const question = text.trim();

    setValue("");
    setError("");

    const pendingMessages: UiMessage[] = retry || question === error
      ? messages
      : [...messages, { role: "user", text: question }];
    setMessages(pendingMessages);

    setLoading(true);

    try {
      const response = await sendChat({
        question,
        session_id: sessionId,
        service_category: null,
      });

      const nextMessages: UiMessage[] = [
        ...pendingMessages,
        { role: "bot", text: response.answer, response },
      ];
      setMessages(nextMessages);
      setConversation((previous) => ({
        id: response.session_id,
        messages: nextMessages,
        rated: previous?.rated,
      }));
    } catch {
      setError(question);
      setValue((current) => current || question);
    } finally {
      setLoading(false);
    }
  };

  const newConversation = () => {
    setMessages([]);
    setConversation(null);
    setValue("");
    setError("");
    setFeedback("idle");
    setConfirmedDelete(false);
    setDeleteError(false);
  };

  async function rateConversation(helpful: boolean) {
    if (!sessionId || feedback === "pending" || feedback === "saved") return;
    setFeedback("pending");
    try {
      await submitFeedback(sessionId, helpful);
      setConversation((current) => current ? { ...current, rated: true } : current);
      setFeedback("saved");
    } catch {
      setFeedback("error");
    }
  }

  async function removeConversation() {
    if (!sessionId || deleting) return;
    setDeleting(true);
    setDeleteError(false);
    try {
      await deleteSession(sessionId);
      newConversation();
    } catch {
      setDeleteError(true);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <Shell>
      <main className="page wrap assistant-page">
        <div className="page-intro centered">
          <Badge>المساعد الذكي للخدمات الحكومية</Badge>

          <h1>اسأل حقي</h1>

          <p>
            اسألني عن الخدمات والإجراءات الحكومية، وسأساعدك في الوصول
            للمعلومات والمصادر الرسمية.
          </p>
        </div>

        <div className="chat-shell">
          <div className="chat-head">
            <span className="assistant-avatar">ح</span>

            <div>
              <b>حقي — المساعد الذكي</b>

              <small>
                <i></i>{" "}
                {loading
                  ? "جاري التفكير..."
                  : "متاح للمساعدة"}
              </small>
            </div>

            <button type="button" onClick={newConversation} disabled={loading || deleting || feedback === "pending"}>
              محادثة جديدة ↻
            </button>
          </div>

          <div className="chat-body" ref={chatBody} role="log" aria-label="رسائل المحادثة">
            {messages.length === 0 ? (
              <div className="welcome-chat">
                <span className="assistant-avatar big">ح</span>

                <h2>
                  أهلًا! اسألني عن الخدمات الحكومية
                </h2>

                <p>
                  زي تجديد البطاقة، شهادة الميلاد، أو القيد العائلي.
                  اختار سؤال من تحت أو اكتب سؤالك.
                </p>

                <div className="suggestions">
                  {sampleQuestions.map((question) => (
                    <button
                      key={question}
                      type="button"
                      disabled={loading}
                      onClick={() => send(question)}
                    >
                      {question}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message, index) => {
                const result = message.response;

                const showStructuredGuidance =
                  message.role === "bot" &&
                  result?.decision_type === "answered" &&
                  result.structured_guidance &&
                  result.generation?.status !== "generated" &&
                  !(
                    result.evidence_coverage?.missing_requested_facts &&
                    result.evidence_coverage.missing_requested_facts.length > 0 &&
                    Object.values(result.evidence_coverage.slot_states || {}).every(
                      (s) => s === "not_mentioned_in_source"
                    )
                  );

                return (
                  <div
                    key={index}
                    className={`message ${message.role}`}
                  >
                    {message.role === "bot" && (
                      <span className="assistant-avatar tiny">
                        ح
                      </span>
                    )}

                    <div className="bubble">
                      {!showStructuredGuidance && (
                        <p>{message.text}</p>
                      )}

                      {result?.decision_type ===
                        "clarification_needed" &&
                        result.clarification_options &&
                        result.clarification_options.length > 0 && (
                          <div className="suggestions">
                            <p>
                              اختاري الإجابة المناسبة:
                            </p>

                            {result.clarification_options.map(
                              (option) => (
                                <button
                                  key={option}
                                  type="button"
                                  disabled={loading}
                                  onClick={() => send(option)}
                                >
                                  {option}
                                </button>
                              ),
                            )}
                          </div>
                        )}

                      {showStructuredGuidance && (
                        <div className="guidance">
                          {result.structured_guidance
                            ?.specific_service && (
                            <p>
                              <strong>الخدمة:</strong>{" "}
                              {
                                result.structured_guidance
                                  .specific_service
                              }
                            </p>
                          )}

                          {result.structured_guidance
                            ?.procedural_steps &&
                            result.structured_guidance
                              .procedural_steps.length > 0 && (
                              <div>
                                <strong>
                                  خطوات الإجراء:
                                </strong>

                                <ol>
                                  {result.structured_guidance.procedural_steps.map(
                                    (step, i) => (
                                      <li key={i}>{step}</li>
                                    ),
                                  )}
                                </ol>
                              </div>
                            )}

                          {result.structured_guidance
                            ?.required_documents &&
                            result.structured_guidance
                              .required_documents.length > 0 && (
                              <div>
                                <strong>
                                  المستندات المطلوبة:
                                </strong>

                                <ul>
                                  {result.structured_guidance.required_documents.map(
                                    (doc, i) => (
                                      <li key={i}>{doc}</li>
                                    ),
                                  )}
                                </ul>
                              </div>
                            )}

                          {result.structured_guidance
                            ?.responsible_authority && (
                            <p>
                              <strong>الجهة المسؤولة:</strong>{" "}
                              {
                                result.structured_guidance
                                  .responsible_authority
                              }
                            </p>
                          )}

                          {result.structured_guidance
                            ?.fees_and_duration && (
                            <p>
                              <strong>الرسوم والمدة:</strong>{" "}
                              {
                                result.structured_guidance
                                  .fees_and_duration
                              }
                            </p>
                          )}

                          {(!result.citations ||
                            result.citations.length === 0) &&
                            result.structured_guidance
                              ?.reference_and_verification && (
                              <p>
                                <strong>
                                  المرجع وحالة التحقق:
                                </strong>{" "}
                                {
                                  result.structured_guidance
                                    .reference_and_verification
                                }
                              </p>
                            )}

                          {result.structured_guidance
                            ?.methodological_note && (
                            <small>
                              {
                                result.structured_guidance
                                  .methodological_note
                              }
                            </small>
                          )}
                        </div>
                      )}

                      {result?.decision_type === "safe_abstention" &&
                        result.evidence_validation?.abstention_reason &&
                        result.evidence_validation.abstention_reason.trim() !==
                          message.text.trim() && (
                          <div>
                            <small>
                              {result.evidence_validation.abstention_reason}
                            </small>
                          </div>
                        )}

                      {(!result?.citations ||
                        result.citations.length === 0) &&
                        result?.sources &&
                        result.sources.length > 0 && (
                          <div className="source-line">
                            <strong>المصادر:</strong>

                            <ul>
                              {result.sources.map(
                                (source, i) => (
                                  <li key={i}>{source}</li>
                                ),
                              )}
                            </ul>
                          </div>
                        )}

                      {result?.official_search?.search_performed && (
                        <div className="source-line" role="status" aria-label="البحث في المواقع الحكومية الرسمية">
                          <strong>تم البحث في المواقع الحكومية الرسمية:</strong>{" "}
                          {result.official_search.authorities_searched.join("، ")}
                          {result.official_search.searched_at && (
                            <small>
                              {" "}
                              — تاريخ الاسترجاع:{" "}
                              {new Date(result.official_search.searched_at).toLocaleDateString("ar-EG")}
                            </small>
                          )}
                        </div>
                      )}

                      {result?.evidence_coverage?.missing_requested_facts &&
                        result.evidence_coverage.missing_requested_facts.length > 0 && (
                          <div className="source-line" role="note" aria-label="معلومات غير مذكورة في المصدر الرسمي">
                            <strong>معلومات طُلبت ولم ترد في المصادر الرسمية المراجَعة:</strong>{" "}
                            {result.evidence_coverage.missing_requested_facts.join("، ")}
                          </div>
                        )}

                      {result?.citations &&
                        result.citations.length > 0 && (
                          <div className="source-line">
                            <strong>
                              المراجع الرسمية:
                            </strong>

                            {result.citations.map(
                              (citation, i) => (
                                <p key={i}>
                                  {citation.title ||
                                    citation.doc_code}

                                  {citation.authority &&
                                    ` — ${citation.authority}`}

                                  {citation.original_url && (
                                    <>
                                      {" — "}

                                      <a
                                        href={
                                          citation.original_url
                                        }
                                        target="_blank"
                                        rel="noreferrer"
                                      >
                                        عرض المصدر ↗
                                      </a>
                                    </>
                                  )}

                                  {citation.reviewed_at && (
                                    <small>
                                      {" "}
                                      — تاريخ تسجيل المراجعة البشرية:{" "}
                                      {citation.reviewed_at}
                                    </small>
                                  )}
                                </p>
                              ),
                            )}
                          </div>
                        )}

                      {message.role === "bot" && (
                        <small>{disclaimer}</small>
                      )}
                    </div>
                  </div>
                );
              })
            )}

            {loading && (
              <div className="message bot">
                <span className="assistant-avatar tiny">
                  ح
                </span>

                <div className="bubble">
                  <p>
                    جاري البحث عن إجابة مناسبة...
                  </p>
                </div>
              </div>
            )}
          </div>

          {error && (
            <div className="panel">
              <p>
                تعذّر إرسال السؤال. حاولي مرة تانية.
              </p>

              <button
                type="button"
                onClick={() => send(error, true)}
              >
                إعادة المحاولة
              </button>
            </div>
          )}

          {sessionId && (
            <div className="chat-actions" aria-label="خيارات المحادثة">
              {feedback === "saved" ? <p role="status">تم حفظ تقييمك.</p> : (
                <>
                  <p>هل المحادثة كانت مفيدة؟</p>
                  <button className="outline-btn" disabled={feedback === "pending" || deleting} onClick={() => rateConversation(true)}>مفيدة</button>
                  <button className="outline-btn" disabled={feedback === "pending" || deleting} onClick={() => rateConversation(false)}>غير مفيدة</button>
                  {feedback === "error" && <p role="alert">تعذّر حفظ التقييم.</p>}
                </>
              )}
              {confirmedDelete ? (
                <>
                  <button className="outline-btn" disabled={deleting || loading || feedback === "pending"} onClick={removeConversation}>تأكيد حذف المحادثة</button>
                  <button className="outline-btn" disabled={deleting} onClick={() => { setConfirmedDelete(false); setDeleteError(false); }}>إلغاء</button>
                </>
              ) : <button className="outline-btn" onClick={() => setConfirmedDelete(true)}>حذف المحادثة</button>}
              {deleteError && <p role="alert">تعذّر حذف المحادثة.</p>}
            </div>
          )}

          <form
            className="chat-input"
            onSubmit={(event) => {
              event.preventDefault();
              send();
            }}
          >
            <input
              value={value}
              onChange={(event) =>
                setValue(event.target.value)
              }
              aria-label="سؤالك للمساعد"
              placeholder="اكتب سؤالك بالعربي..."
              disabled={loading}
            />

            <button
              type="submit"
              disabled={loading || deleting || !value.trim()}
            >
              {loading ? "انتظر..." : "إرسال ←"}
            </button>
          </form>

          <p className="privacy-note">
            يتم إرسال سؤالك إلى خادم المساعد لمعالجته.
            لا تكتب بيانات شخصية مثل رقمك القومي.
          </p>
        </div>

        <div className="panel reading-help">
          <h3>إزاي تقرأ الإجابة؟</h3>

          <ul>
            <li>
              الإجابة مدعومة بالمعلومات المتاحة من مصادر النظام.
            </li>

            <li>
              لو محتاج توضيح، اختار الإجابة المناسبة عشان نكمل
              المحادثة.
            </li>

            <li>
              لو الأدلة غير كافية، حقي مش هيخمّن وهيبلغك بذلك.
            </li>

            <li>
              تقدر تراجع المصادر الرسمية من الروابط المرفقة
              بالإجابة.
            </li>
          </ul>
        </div>

        <div className="tool-links">
          <Link to="/services">دليل الخدمات</Link>

          <Link to="/document-check">
            فحص المستندات
          </Link>

          <Link to="/sources">
            المصادر والموثوقية
          </Link>
        </div>
      </main>
    </Shell>
  );
}

export default Assistant;