/**
 * Loads /api/results once and shares it with every page (React context).
 * Every number the app shows comes from these files in results/.
 */
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, type Health, type Results } from "@/lib/api";

interface Ctx { results: Results | null; health: Health | null; error: string | null; loading: boolean }
const ResultsContext = createContext<Ctx>({ results: null, health: null, error: null, loading: true });

export function ResultsProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<Ctx>({ results: null, health: null, error: null, loading: true });
  useEffect(() => {
    Promise.all([api.results(), api.health()])
      .then(([results, health]) => setState({ results, health, error: null, loading: false }))
      .catch((e) => setState({ results: null, health: null, error: String(e), loading: false }));
  }, []);
  return <ResultsContext.Provider value={state}>{children}</ResultsContext.Provider>;
}

export const useResults = () => useContext(ResultsContext);
