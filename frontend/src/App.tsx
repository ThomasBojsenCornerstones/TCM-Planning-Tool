import { Navigate, Route, Routes } from "react-router-dom";
import { Footer } from "./components/Footer";
import { Header } from "./components/Header";
import { PlaceholderPage } from "./pages/PlaceholderPage";
import { RulesPage } from "./pages/RulesPage";
import { MENU } from "./routes";

export function App() {
  return (
    <div className="app">
      <Header />
      <main className="main">
        <Routes>
          <Route path="/" element={<Navigate to={MENU[0].path} replace />} />
          {MENU.map((item) => (
            <Route
              key={item.key}
              path={item.path}
              element={item.key === "rules" ? <RulesPage /> : <PlaceholderPage pageKey={item.key} />}
            />
          ))}
          <Route path="*" element={<Navigate to={MENU[0].path} replace />} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}
