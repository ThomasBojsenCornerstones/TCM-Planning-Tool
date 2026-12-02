import "@fontsource/open-sans/400.css";
import "@fontsource/open-sans/600.css";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { App } from "./App";
import "./i18n";
import { FactoryProvider } from "./state/factory";
import "./theme/global.css";
import { applyTokens } from "./theme/tokens";

applyTokens();
const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 10_000 } } });

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <FactoryProvider>
          <App />
        </FactoryProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
