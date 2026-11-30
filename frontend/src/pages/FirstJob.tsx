import { Link } from "react-router-dom";
import Shell from "../components/layout/Shell";

export default function FirstJob() {
  return (
    <Shell>
      <main className="page wrap narrow">
        <div className="page-intro">
          <h1>دليل أول وظيفة</h1>
          <p>لو جهة العمل طلبت منك كعب العمل، هتلاقي هنا طريقة الوصول للخدمة الرسمية.</p>
        </div>
        <article className="panel">
          <h2>شهادة القيد (كعب العمل)</h2>
          <p>وزارة الاتصالات ووزارة العمل أعلنتا إتاحة شهادة القيد للتقديم الإلكتروني على مصر الرقمية.</p>
          <ol>
            <li>افتحي مصر الرقمية وسجّلي الدخول بحسابك.</li>
            <li>من خدمات وزارة العمل، اختاري خدمة شهادة القيد أو كعب العمل.</li>
            <li>راجعي المتطلبات الظاهرة في الخدمة وكمّلي التقديم هناك.</li>
          </ol>
          <div className="tool-links">
            <a href="https://digital.gov.eg/" target="_blank" rel="noreferrer">افتحي مصر الرقمية</a>
            <a href="https://mcit.gov.eg/ar/Media_Center/Press_Room/Press_Releases/100171" target="_blank" rel="noreferrer">إعلان وزارة الاتصالات</a>
          </div>
          <p>تاريخ الإعلان الرسمي ٦ مايو ٢٠٢٦.</p>
        </article>
        <div className="tool-links">
          <Link to="/services/employment-certificate">تفاصيل كعب العمل</Link>
          <Link to="/services/insurance-number-lookup">الاستعلام عن الرقم التأميني</Link>
          <Link to="/services/insurance-number-registration">تسجيل رقم تأميني لأول مرة</Link>
          <Link to="/services">دليل الخدمات</Link>
        </div>
      </main>
    </Shell>
  );
}
