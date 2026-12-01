import { Link } from "react-router-dom";
import Shell from "../components/layout/Shell";

export default function NotFound() {
  return (
    <Shell>
      <main className="page wrap narrow">
        <div className="panel">
          <h1>الصفحة غير موجودة</h1>
          <p>راجعي الرابط أو اختاري الخدمة المطلوبة من دليل الخدمات.</p>
          <div className="tool-links">
            <Link to="/services">دليل الخدمات</Link>
            <Link to="/">الصفحة الرئيسية</Link>
          </div>
        </div>
      </main>
    </Shell>
  );
}
