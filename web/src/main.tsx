import { StrictMode, Suspense, lazy, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Context } from './context';
import { loadData, manifestData } from './data';
import type { Filters, Manifest, OverviewData } from './domain';
import { State } from './components';
import './style.css';

const PAGES = [
  ['overview', 'Overview', '01'], ['survey', 'Survey explorer', '02'], ['benchmark', 'Model benchmark', '03'],
  ['calibration', 'Calibration lab', '04'], ['shift', 'Shift explorer', '05'], ['population', 'Population & geometry', '06'], ['reproducibility', 'Reproducibility', '07'],
] as const;
const COMPONENTS = {
  overview: lazy(() => import('./pages/Overview')), survey: lazy(() => import('./pages/Survey')),
  benchmark: lazy(() => import('./pages/Benchmark')), calibration: lazy(() => import('./pages/Calibration')),
  shift: lazy(() => import('./pages/Shift')), population: lazy(() => import('./pages/Population')),
  reproducibility: lazy(() => import('./pages/Reproducibility')),
};
function routeState() {
  const [path, query = ''] = window.location.hash.slice(1).split('?'); const params = new URLSearchParams(query);
  return { page: (path || '/overview').replace(/^\//, ''), filters: { feature: params.get('feature') || 'F1', cohort: params.get('cohort') || 'all', seed: params.get('seed') || 'mean' } };
}
function App() {
  const [route, setRoute] = useState(routeState); const [menu, setMenu] = useState(false);
  const [theme, setTheme] = useState(() => { try { return localStorage.getItem('redshiftlab-theme') || 'light'; } catch { return 'light'; } });
  const [dataset, setDataset] = useState<{ manifest: Manifest; overview: OverviewData } | null>(null);
  const [error, setError] = useState<string | null>(null); const [attempt, setAttempt] = useState(0);
  useEffect(() => { const listen = () => { setRoute(routeState()); setMenu(false); }; window.addEventListener('hashchange', listen); return () => window.removeEventListener('hashchange', listen); }, []);
  useEffect(() => { document.documentElement.dataset.theme = theme; try { localStorage.setItem('redshiftlab-theme', theme); } catch { /* Storage is optional. */ } }, [theme]);
  useEffect(() => { let active = true; setError(null); manifestData().then(async manifest => ({ manifest, overview: await loadData<OverviewData>('overview.json', manifest) })).then(data => { if (active) setDataset(data); }).catch(e => { if (active) setError(String(e.message)); }); return () => { active = false; }; }, [attempt]);
  const synthetic = dataset?.manifest.evidence_kind === 'synthetic_fixture';
  const current = PAGES.find(p => p[0] === route.page);
  useEffect(() => { document.title = `${synthetic ? 'Synthetic engineering fixture · ' : ''}${current?.[1] || 'View unavailable'} — RedshiftLab`; }, [current, synthetic]);
  useEffect(() => {
    if (!dataset) return;
    const main = document.querySelector('main')!;
    const focus = () => { const heading = [...main.querySelectorAll<HTMLElement>(`h1[data-page-number="${current?.[2] || 'unknown'}"]`)].find(h => h.getClientRects().length); if (heading) { heading.focus({ preventScroll: true }); return true; } return false; };
    if (focus()) return;
    const observer = new MutationObserver(() => { if (focus()) observer.disconnect(); });
    observer.observe(main, { childList: true, subtree: true, attributes: true, attributeFilter: ['style'] });
    return () => observer.disconnect();
  }, [route.page, dataset]);
  const hasFeature = ['benchmark', 'calibration', 'shift', 'population'].includes(route.page);
  const hasCohort = ['benchmark', 'calibration', 'population'].includes(route.page);
  const filters: Filters = { feature: hasFeature && dataset?.manifest.feature_sets.includes(route.filters.feature) ? route.filters.feature : 'F1', cohort: hasCohort && dataset?.manifest.cohorts.some(c => c.id === route.filters.cohort) ? route.filters.cohort : 'all', seed: ['benchmark', 'calibration'].includes(route.page) && ['mean', '17', '43', '101'].includes(route.filters.seed) ? route.filters.seed : 'mean' };
  function setFilter(key: keyof Filters, value: string) { const next = { ...filters, [key]: value }; window.location.hash = `/${route.page}?${new URLSearchParams(next)}`; }
  const Active = COMPONENTS[route.page as keyof typeof COMPONENTS];
  return <>
    <a className="skip-link" href="#main" onClick={e => { e.preventDefault(); const main = document.getElementById('main'); main?.focus(); main?.scrollIntoView(); }}>Skip to research content</a>
    <aside className="sidebar" aria-label="Research navigation">
      <a className="brand" href="#/overview"><img src={`${import.meta.env.BASE_URL}mark.svg`} alt="" /><span>Redshift<span className="brand-light">Lab</span><small>RESEARCH EXPLORER</small></span></a>
      <button className="mobile-menu" onClick={() => setMenu(!menu)} aria-expanded={menu} aria-controls="research-navigation">{menu ? 'Close navigation' : 'Explore sections'}<span aria-hidden="true">{menu ? '−' : '+'}</span></button>
      <div id="research-navigation" className={menu ? 'nav-area open' : 'nav-area'}><p className="nav-label">THE RESEARCH ATLAS</p><nav>{PAGES.map(([id, name, n]) => <a key={id} href={`#/${id}`} className={route.page === id ? 'active' : ''} aria-current={route.page === id ? 'page' : undefined}><span className="nav-number">{n}</span>{name}<span className="nav-arrow" aria-hidden="true">↗</span></a>)}</nav>
        <div className="sidebar-note"><span className="tiny-dot" />FROZEN EVALUATION<p>DESI DR1<br />Legacy Surveys DR9</p><small>Local research preview<br />Aggregate data only</small></div>
      </div>
      <button className="theme-switch" onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')} aria-pressed={theme === 'dark'} aria-label={`${theme === 'light' ? 'Light' : 'Dark'} appearance: switch to ${theme === 'light' ? 'dark' : 'light'} theme`}><span aria-hidden="true">{theme === 'light' ? '◐' : '◑'}</span>{theme === 'light' ? 'Light' : 'Dark'} appearance</button>
    </aside>
    <div className="workspace"><header className="topbar"><span>RedshiftLab <span className="top-slash">/</span> {current?.[1] || 'View unavailable'}</span><div><span className="status-chip">Phase 08 · locked results</span><a href="#/reproducibility" className="top-link">Provenance <span aria-hidden="true">↗</span></a></div></header>
      <div className={synthetic ? 'evidence-banner synthetic' : 'evidence-banner'} role="status">{!dataset ? <><strong>VERIFYING EXPORT</strong><span>Waiting for evidence and provenance checks.</span></> : synthetic ? <><strong>SYNTHETIC ENGINEERING FIXTURE</strong><span>Not scientific findings. All views are demonstration-only; downloads are disabled.</span></> : <><span className="tiny-dot" /><strong>MEASURED · FROZEN</strong><span>Restricted labeled population · final holdout already exposed · no live inference</span></>}</div>
      <main id="main" tabIndex={-1} aria-busy={!dataset && !error}>
        {error ? <State error={error} retry={() => setAttempt(x => x + 1)} /> : !dataset ? <State /> : <Context.Provider value={{ ...dataset, filters, setFilter }}>
          {['benchmark', 'calibration', 'shift', 'population'].includes(route.page) && <section className="filterbar" aria-label="Frozen comparison filters"><label className="field"><span>Photometric features</span><select aria-label="Photometric features" value={filters.feature} onChange={e => setFilter('feature', e.target.value)}><option value="F1">F1 · optical + WISE</option><option value="F0">F0 · optical only</option></select></label>{route.page !== 'shift' && <label className="field"><span>Frozen cohort</span><select aria-label="Frozen cohort" value={filters.cohort} onChange={e => setFilter('cohort', e.target.value)}>{dataset.manifest.cohorts.map(c => <option key={c.id} value={c.id}>{c.label} · {c.rows.toLocaleString()}</option>)}</select></label>}{['benchmark', 'calibration'].includes(route.page) ? <label className="field"><span>Fit realization</span><select aria-label="Fit realization" value={filters.seed} onChange={e => setFilter('seed', e.target.value)}><option value="mean">Mean of 3 fixed seeds</option>{dataset.manifest.seeds.map(s => <option key={s} value={s}>Seed {s}</option>)}</select></label> : <span className="filter-caption">Fixed seeds 17 / 43 / 101</span>}</section>}
          <Suspense fallback={<State />}>{Active ? <Active /> : <section className="state"><h1 data-page-number="unknown" tabIndex={-1}>View not found</h1><p>This section is not in the frozen research atlas.</p><a href="#/overview">Return to overview</a></section>}</Suspense>
          <footer className="footer"><span>DESI DR1 × Legacy Surveys DR9<br /><strong>{dataset.manifest.source_run}</strong> · {dataset.manifest.input_manifests.source_run.slice(0, 12)}</span><span>Conditional uncertainty · fixed fits<br />Current cohort: {dataset.manifest.cohorts.find(c => c.id === filters.cohort)!.blocks} sky blocks; seeds are not independent skies.</span><a href="#/reproducibility">Definitions, limitations & provenance ↗</a></footer>
        </Context.Provider>}
      </main>
    </div>
  </>;
}
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
