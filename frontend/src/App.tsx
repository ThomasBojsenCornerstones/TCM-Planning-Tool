import type { ReactElement } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Footer } from "./components/Footer";
import { Header } from "./components/Header";
import { DecisionsPage } from "./pages/DecisionsPage";
import { FactoriesPage } from "./pages/FactoriesPage";
import { HistoryPage } from "./pages/HistoryPage";
import { ImportPage } from "./pages/ImportPage";
import { PlanPage } from "./pages/PlanPage";
import { RulesPage } from "./pages/RulesPage";
import { SchedulePage } from "./pages/SchedulePage";
import { SendPage } from "./pages/SendPage";
import { MENU } from "./routes";

const PAGES: Record<string, ReactElement> = {
  import: <ImportPage />,
  plan: <PlanPage />,
  decisions: <DecisionsPage />,
  schedule: <SchedulePage />,
  send: <SendPage />,
  rules: <RulesPage />,
  factories: <FactoriesPage />,
  history: <HistoryPage />,
};

export function App() {
  const { pathname } = useLocation();
  const wide = pathname === "/plan";
  return (
    <div className="app">
      <Header />
      <main className={wide ? "main main--wide" : "main"} key={pathname}>
        <Routes>
          <Route path="/" element={<Navigate to={MENU[0].path} replace />} />
          {MENU.map((item) => (
            <Route key={item.key} path={item.path} element={PAGES[item.key]} />
          ))}
          <Route path="*" element={<Navigate to={MENU[0].path} replace />} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}
