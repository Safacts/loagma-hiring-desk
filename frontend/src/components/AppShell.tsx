import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { BriefcaseBusiness, ChevronRight, CircleUserRound, GitBranch, Layers3, Menu, ShieldCheck, UsersRound } from "lucide-react";

const navigation = [
  { to: "/applications", label: "Applications", icon: UsersRound },
  { to: "/pipeline", label: "Hiring pipeline", icon: GitBranch },
];

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!mobileOpen) return;
    closeButtonRef.current?.focus();
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileOpen(false);
        menuButtonRef.current?.focus();
      }
    };
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [mobileOpen]);

  const closeMobile = () => setMobileOpen(false);

  return (
    <div className="app-shell">
      {mobileOpen && <button className="sidebar-overlay" type="button" aria-label="Close navigation" onClick={closeMobile} />}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="brand-lockup">
          <div className="brand-mark"><Layers3 size={22} strokeWidth={2.4} /></div>
          <div>
            <div className="brand-name">Loagma</div>
            <div className="brand-product">Hiring Desk</div>
          </div>
        </div>
        <button ref={closeButtonRef} className="sidebar-close" type="button" aria-label="Close navigation" onClick={closeMobile}>×</button>
        <div className="sidebar-rule" />
        <div className="nav-label">Workspace</div>
        <nav id="primary-navigation" className="primary-nav" aria-label="Primary navigation">
          {navigation.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} onClick={closeMobile} className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`}>
              <Icon size={18} />
              <span>{label}</span>
              <ChevronRight className="nav-chevron" size={15} />
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="local-note"><ShieldCheck size={16} /><span>Local demonstration</span></div>
          <a className="api-link" href="/api/docs" target="_blank" rel="noreferrer" onClick={closeMobile}>
            <BriefcaseBusiness size={15} /> API documentation
          </a>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button ref={menuButtonRef} className="mobile-menu-button" type="button" aria-label="Open navigation" aria-controls="primary-navigation" aria-expanded={mobileOpen} onClick={() => setMobileOpen((open) => !open)}><Menu size={19} /></button>
          <div className="mobile-brand"><span>Loagma Hiring Desk</span></div>
          <div className="topbar-spacer" />
          <div className="demo-identity"><CircleUserRound size={18} /><span>Demo Recruiter</span><span className="identity-dot" /></div>
        </header>
        <div className="demo-banner"><span>Local demo</span> Fictional applicant data only. No production integration is enabled.</div>
        <div className="page-container"><Outlet /></div>
      </main>
    </div>
  );
}
