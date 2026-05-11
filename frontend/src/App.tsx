import { NavLink, Route, Routes } from "react-router-dom";
import { AuditPage } from "./pages/AuditPage";
import { DashboardPage } from "./pages/DashboardPage";
import { PlaygroundPage } from "./pages/PlaygroundPage";

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `px-3 py-2 rounded-md text-sm font-medium ${
    isActive ? "bg-sentinel-accent/20 text-white" : "text-slate-400 hover:text-white"
  }`;

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-sentinel-border bg-sentinel-card/80 backdrop-blur">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <span className="h-8 w-8 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 inline-block" />
            <div>
              <div className="font-semibold text-white">Sentinel</div>
              <div className="text-xs text-slate-500">AI Agent Security · Phase 1</div>
            </div>
          </div>
          <nav className="flex gap-1">
            <NavLink to="/" className={linkClass} end>
              대시보드
            </NavLink>
            <NavLink to="/audit" className={linkClass}>
              감사
            </NavLink>
            <NavLink to="/playground" className={linkClass}>
              테스트
            </NavLink>
          </nav>
        </div>
      </header>
      <main className="flex-1 max-w-6xl mx-auto w-full px-4 py-6">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/audit" element={<AuditPage />} />
          <Route path="/playground" element={<PlaygroundPage />} />
        </Routes>
      </main>
      <footer className="border-t border-sentinel-border py-4 text-center text-xs text-slate-500">
        규칙 기본 · 옵션 LLM 보조 · 로컬 SQLite 감사
      </footer>
    </div>
  );
}
