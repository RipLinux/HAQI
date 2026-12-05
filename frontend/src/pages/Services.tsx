import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Shell from "../components/layout/Shell";
import Badge from "../components/common/Badge";
import ServiceCard from "../components/services/ServiceCard";
import { getServices } from "../services/api";
import type { ApiService } from "../types/api";
import type { GovernmentService } from "../types/domain";
import { normalizeArabicText } from "../utils/arabicText.js";
import { useSavedServices } from "../utils/savedServices";
import { aggregateServiceVerificationStatus } from "../utils/sourceVerification";

const serviceNames: Record<string, string> = {
  "birth-certificate": "استخراج شهادة ميلاد مميكنة",
  "national-id": "بطاقة الرقم القومي",
  "family-record": "استخراج قيد عائلي",
  "egyptian-passport": "استخراج جواز سفر مصري",
  "notary-power-of-attorney": "عمل توكيل رسمي",
  "takaful-and-karama": "برنامج تكافل وكرامة",
};

function createServiceCards(apiServices: ApiService[]): GovernmentService[] {
  const grouped = new Map<string, ApiService[]>();

  apiServices.forEach((service) => {
    const current = grouped.get(service.service_slug) ?? [];
    current.push(service);
    grouped.set(service.service_slug, current);
  });

  return Array.from(grouped.entries()).map(([slug, records]) => {
    const first = records[0];

    const description =
      slug === "national-id"
        ? "إصدار بطاقة الرقم القومي أو تجديدها أو استخراج بدل فاقد أو تالف."
        : "اعرف الخطوات والمستندات المطلوبة والجهة المسؤولة عن الخدمة.";

    return {
      id: slug,
      name: serviceNames[slug] ?? first.service_name_ar,
      cat: first.service_category,
      desc: description,
      status: "متاح",
      verificationStatus: aggregateServiceVerificationStatus(records),
    };
  });
}

function Services() {
  const [search, setSearch] = useState("");
  const [params, setParams] = useSearchParams();
  const requestedCategory = params.get("category");
  const showSaved = params.get("saved") === "1";
  const { savedServices } = useSavedServices();
  const [services, setServices] = useState<GovernmentService[]>([]);
  const [categories, setCategories] = useState<string[]>(["الكل"]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const cat = requestedCategory && categories.includes(requestedCategory) ? requestedCategory : "الكل";

  useEffect(() => {
    const controller = new AbortController();

    async function loadServices() {
      try {
        setLoading(true);
        setError("");

        const response = await getServices(controller.signal);

        if (controller.signal.aborted) return;

        const cards = createServiceCards(response.services);
        const uniqueCategories = Array.from(
          new Set(cards.map((service) => service.cat))
        );

        setServices(cards);
        setCategories(["الكل", ...uniqueCategories]);
      } catch {
        if (!controller.signal.aborted) {
          setError("حصلت مشكلة أثناء تحميل الخدمات. تأكد إن الاتصال بالـAPI شغال وحاول تاني.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadServices();

    return () => controller.abort();
  }, [attempt]);

  const filtered = useMemo(() => {
    const normalizedSearch = normalizeArabicText(search);
    const saved = new Set(savedServices);

    return services.filter(
      (service) =>
        (!showSaved || saved.has(service.id)) &&
        (cat === "الكل" || service.cat === cat) &&
        normalizeArabicText(service.name + " " + service.desc).includes(
          normalizedSearch
        )
    );
  }, [services, search, cat, showSaved, savedServices]);

  return (
    <Shell>
      <main className="page wrap">
        <div className="page-intro">
          <Badge>دليل الخدمات</Badge>
          <h1>{showSaved ? "خدماتي المحفوظة" : "الخدمات العامة بخطوات واضحة"}</h1>
          <p>
            تصفّح الخدمات الحكومية واعرف الإجراءات والمستندات المطلوبة من
            بيانات الخدمات المتاحة.
          </p>
          <div className="tool-links">
            {showSaved
              ? <Link to="/services">كل الخدمات</Link>
              : <Link to="/services?saved=1">خدماتي المحفوظة</Link>}
            {!showSaved && <Link to="/first-job">دليل أول وظيفة</Link>}
          </div>
        </div>

        <div className="filter-box">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            aria-label="ابحث عن خدمة"
            placeholder="ابحث عن خدمة… مثلًا: ميلاد"
          />

          <div className="chips">
            {categories.map((category) => (
              <button
                type="button"
                aria-pressed={cat === category}
                className={cat === category ? "active" : ""}
                onClick={() => {
                  const next = new URLSearchParams(params);
                  if (category === "الكل") next.delete("category");
                  else next.set("category", category);
                  setParams(next, { replace: true });
                }}
                key={category}
              >
                {category}
              </button>
            ))}
          </div>
        </div>

        {loading && (
          <p className="result-count">جاري تحميل الخدمات...</p>
        )}

        {error && (
          <div className="panel">
            <p role="alert">{error}</p>
            <button
              className="outline-btn"
              onClick={() => setAttempt((current) => current + 1)}
            >
              إعادة المحاولة
            </button>
          </div>
        )}

        {!loading && !error && (
          <>
            <p className="result-count">{filtered.length} خدمة</p>

            {filtered.length > 0 ? (
              <div className="service-grid">
                {filtered.map((service, index) => (
                  <ServiceCard
                    key={service.id}
                    service={service}
                    icon={["▤", "▣", "▧", "♡", "✒", "⌁", "▣", "✚"][index % 8]}
                  />
                ))}
              </div>
            ) : (
              <div className="panel">
                <p>{showSaved && savedServices.length === 0 ? "لسه ما حفظتيش أي خدمة. افتحي تفاصيل أي خدمة واضغطي «حفظ الخدمة»." : "مفيش خدمات مطابقة لبحثك."}</p>
              </div>
            )}
          </>
        )}
      </main>
    </Shell>
  );
}

export default Services;
