import { useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";

function Header() {
  const { pathname } = useLocation();
  const [openOnPath, setOpenOnPath] = useState<string | null>(null);
  const menuOpen = openOnPath === pathname;

  return (
    <>
      <div className="top-alert">نموذج تجريبي · معلومات إرشادية عامة وليست استشارة قانونية</div>
      <header className="header" onKeyDown={(event) => {
        if (event.key === "Escape" && menuOpen) {
          setOpenOnPath(null);
          event.currentTarget.querySelector<HTMLButtonElement>(".nav-toggle")?.focus();
        }
      }}>
        <div className="wrap nav">
          <Link className="brand" to="/" onClick={() => setOpenOnPath(null)}>
            <span className="brand-mark">ح</span>
            <span><b>حقي</b><small>HAQI</small></span>
          </Link>
          <button type="button" className="outline-btn nav-toggle" aria-expanded={menuOpen}
            aria-controls="main-navigation" onClick={() => setOpenOnPath(menuOpen ? null : pathname)}>
            القائمة
          </button>
          <nav id="main-navigation" className={menuOpen ? "nav-open" : ""} aria-label="التنقل الرئيسي"
            onClick={(event) => {
              if ((event.target as HTMLElement).closest("a")) setOpenOnPath(null);
            }}>
            <NavLink to="/" end>الرئيسية</NavLink>
            <NavLink to="/services">دليل الخدمات</NavLink>
            <NavLink to="/assistant">اسأل حقي</NavLink>
            <NavLink to="/document-check">فحص المستندات</NavLink>
            <NavLink to="/sources">المصادر والموثوقية</NavLink>
          </nav>
          <Link className="nav-cta" to="/assistant">اسأل حقي <span>←</span></Link>
        </div>
      </header>
    </>
  );
}

export default Header;
