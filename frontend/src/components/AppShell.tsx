import { NavLink, Outlet } from "react-router-dom";
import { BriefcaseBusiness, ChevronRight, CircleUserRound, GitBranch, Layers3, Menu, ShieldCheck, UsersRound } from "lucide-react";

const navigation = [
  { to: "/applications", label: "Applications", icon: UsersRound },
  { to: "/pipeline", label: "Hiring pipeline", icon: GitBranch },
];

export function AppShell() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup">
          <div className="brand-mark"><Layers3 size={22} strokeWidth={2.4} /></div>
          <div>
            <div className="brand-name">Loagma</div>
            <div className="brand-product">Hiring Desk</div>
          </div>
        </div>
        <div className="sidebar-rule" />
        <div className="nav-label">Workspace</div>
        <nav className="primary-nav" aria-label="Primary navigation">
          {navigation.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`}>
              <Icon size={18} />
              <span>{label}</span>
              <ChevronRight className="nav-chevron" size={15} />
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="local-note"><ShieldCheck size={16} /><span>Local demonstration</span></div>
          <a className="api-link" href="/api/docs" target="_blank" rel="noreferrer">
            <BriefcaseBusiness size={15} /> API documentation
          </a>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="mobile-brand"><Menu size={18} /><span>Loagma Hiring Desk</span></div>
          <div className="topbar-spacer" />
          <div className="demo-identity"><CircleUserRound size={18} /><span>Demo Recruiter</span><span className="identity-dot" /></div>
        </header>
        <div className="demo-banner"><span>Local demo</span> Fictional applicant data only. No production integration is enabled.</div>
        <div className="page-container"><Outlet /></div>
      </main>
    </div>
  );
}
