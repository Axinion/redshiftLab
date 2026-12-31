import { createContext, useContext, useEffect, useState } from 'react';
import type { Filters, Manifest, OverviewData } from './domain';
import { loadData } from './data';

export type ResearchContext = { manifest: Manifest; overview: OverviewData; filters: Filters; setFilter: (key: keyof Filters, value: string) => void };
export const Context = createContext<ResearchContext | null>(null);
export function useResearch() { const c = useContext(Context); if (!c) throw new Error('Research context unavailable'); return c; }
export function useData<T>(name: string) {
  const { manifest } = useResearch();
  const [state, setState] = useState<{ key: string; data: T | null; error: string | null }>({ key: '', data: null, error: null });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true; setState({ key: name, data: null, error: null });
    loadData<T>(name, manifest).then(data => { if (active) setState({ key: name, data, error: null }); }).catch(e => { if (active) setState({ key: name, data: null, error: String(e.message) }); });
    return () => { active = false; };
  }, [name, manifest, attempt]);
  return { data: state.key === name ? state.data : null, error: state.key === name ? state.error : null, retry: () => setAttempt(x => x + 1) };
}
