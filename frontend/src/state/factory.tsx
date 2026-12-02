import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, type Scope } from "../api/client";

type FactoryState = { factories: Scope[]; factoryId: string | null; setFactoryId: (id: string) => void };

const FactoryContext = createContext<FactoryState>({ factories: [], factoryId: null, setFactoryId: () => {} });
const STORAGE_KEY = "planning.factory";

function stored(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

export function FactoryProvider({ children }: { children: ReactNode }) {
  const { data } = useQuery({ queryKey: ["scopes"], queryFn: api.scopes });
  const factories = useMemo(() => (data ?? []).filter((s) => s.kind === "factory"), [data]);
  const [chosen, setChosen] = useState<string | null>(stored);

  useEffect(() => {
    if (factories.length && !factories.some((f) => f.id === chosen)) setChosen(factories[0].id);
  }, [factories, chosen]);

  const value = useMemo<FactoryState>(
    () => ({
      factories,
      factoryId: factories.some((f) => f.id === chosen) ? chosen : null,
      setFactoryId: (id) => {
        setChosen(id);
        try {
          localStorage.setItem(STORAGE_KEY, id);
        } catch {
          /* not remembered */
        }
      },
    }),
    [factories, chosen],
  );
  return <FactoryContext.Provider value={value}>{children}</FactoryContext.Provider>;
}

export const useFactory = () => useContext(FactoryContext);
