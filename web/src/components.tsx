import { useId, useState } from 'react';
import type { ReactNode } from 'react';
import { useResearch } from './context';
import { DATA_ROOT } from './data';
import { familyOf, formatValue, intervalText, methodLabel, numeric } from './domain';
import type { Pair, RecordRow, Scalar } from './domain';

export function Panel({ title, eyebrow, children, className = '' }: { title?: string; eyebrow?: string; children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>{(title || eyebrow) && <header className="panel-heading">{eyebrow && <p className="eyebrow">{eyebrow}</p>}{title && <h2>{title}</h2>}</header>}{children}</section>;
}
export function PageTitle({ number, title, children }: { number: string; title: string; children: ReactNode }) {
  return <header className="page-title"><p className="eyebrow">Research atlas <span>/ {number}</span></p><h1 data-page-number={number} tabIndex={-1}>{title}</h1><p className="lead">{children}</p></header>;
}
export function State({ error, retry, empty, children }: { error?: string | null; retry?: () => void; empty?: boolean; children?: ReactNode }) {
  if (error) return <div className="state error" role="alert"><h2>View unavailable</h2><p>{error}</p>{retry && <button onClick={retry}>Retry this view</button>}</div>;
  if (empty) return <div className="state"><span className="state-mark">∅</span><h2>Empty frozen cohort</h2><p>This predeclared category contains zero test objects and zero sky blocks. No metric, interval or curve is estimable. The category is retained.</p>{children}</div>;
  return <div className="state loading" role="status" aria-live="polite"><span className="loading-line" /><p>Loading verified frozen aggregates…</p></div>;
}
export function Note({ children, warning = false }: { children: ReactNode; warning?: boolean }) { return <aside className={warning ? 'note warning' : 'note'}>{children}</aside>; }
export function Download({ file, children }: { file: string; children: ReactNode }) {
  const { manifest } = useResearch(); const synthetic = manifest.evidence_kind !== 'measured_locked';
  return <a className="text-link" href={DATA_ROOT + file} download aria-disabled={synthetic} onClick={e => { if (synthetic) e.preventDefault(); }} title={synthetic ? 'Downloads are disabled in a synthetic engineering fixture.' : 'Download the frozen file'}>{children}<span aria-hidden="true"> ↓</span></a>;
}
export function ContextStrip({ source = 'Phase08 locked evaluation', training = false }: { source?: string; training?: boolean }) {
  const { manifest, filters } = useResearch(); const cohort = manifest.cohorts.find(c => c.id === filters.cohort)!;
  return <div className="context-strip" aria-label="Current data context"><span>{manifest.evidence_kind === 'measured_locked' ? 'Measured · locked' : 'Synthetic fixture'}</span><span>{source}</span>{training ? <span>Frozen source/adaptation diagnostics</span> : <><span>{cohort.label}</span><span>{cohort.rows.toLocaleString()} objects</span><span>{cohort.blocks} sky blocks</span></>}<span>{filters.feature === 'F1' ? 'Optical + WISE' : 'Optical only'}</span></div>;
}
export function Definition({ metric }: { metric: string }) {
  const { manifest } = useResearch(); const d = manifest.definitions[metric];
  return <p className="definition"><strong>{d?.label || metric.replaceAll('_', ' ')}</strong> · {d?.unit || 'See source metadata'}. {d?.definition || 'Exact saved diagnostic; see the downloadable source metadata.'}</p>;
}
export function MetricPicker({ value, onChange, choices }: { value: string; onChange: (v: string) => void; choices: string[] }) {
  const id = useId(); const { manifest } = useResearch();
  return <label className="field" htmlFor={id}><span>Metric</span><select aria-label="Metric" id={id} value={value} onChange={e => onChange(e.target.value)}>{choices.map(k => <option key={k} value={k}>{manifest.definitions[k]?.label || k.replaceAll('_', ' ')}</option>)}</select></label>;
}
export function MetricTable({ rows, metric, label = 'Saved metric records' }: { rows: RecordRow[]; metric: string; label?: string }) {
  const [exact, setExact] = useState(false); const [expanded, setExpanded] = useState<string | null>(null); const { manifest } = useResearch();
  const unit = manifest.definitions[metric]?.unit || 'See definition';
  return <div className="data-block"><div className="table-tools"><p>{rows.length} saved outputs · {unit}</p><label className="check"><input type="checkbox" checked={exact} onChange={e => setExact(e.target.checked)} />Exact values</label></div>
    <div className="table-scroll" tabIndex={0} role="region" aria-label={label}><table><caption className="sr-only">{label}. Missing metrics are not supplied by that output type, not zero. Confidence intervals condition on fixed fits.</caption><thead><tr><th scope="col">Method / source</th><th scope="col">Value</th><th scope="col">Paired-block 95% interval</th><th scope="col">N / blocks</th><th scope="col">Inspect</th></tr></thead><tbody>{rows.map((r, i) => {
      const f = familyOf(r); const key = `${f}-${r.descriptor?.seed ?? r.seed ?? 'mean'}-${i}`; const v = r.metrics?.[metric]; const n = numeric(v); const seed = r.descriptor?.seed ?? r.seed;
      return <tr key={key} className={f.includes('P1_selected') ? 'selected-row' : ''}><th scope="row"><span className="method-name">{methodLabel(f)}</span><span className="cell-sub">{f.split('/')[1] === 'random_control' ? 'Random control' : 'Moderate source'}{seed ? ` · seed ${seed}` : ' · mean of 3 seeds'}</span>{expanded === key && <div className="record-details"><p className="eyebrow">All saved metrics</p>{Object.entries(r.metrics || {}).map(([k, value]) => <p key={k}><span>{manifest.definitions[k]?.label || k.replaceAll('_', ' ')}</span><code data-metric={k} data-value={numeric(value) ?? ''}>{formatValue(value, true)}</code></p>)}{!r.metrics && <p>No metrics: empty cohort.</p>}</div>}</th>
        <td className="numeric" data-testid="metric-value" data-family={f} data-metric={metric} data-seed={seed || 'mean'} data-value={n === null ? '' : String(n)} data-status={typeof v === 'object' ? v.status : v === undefined ? 'not_applicable' : 'finite'}><span title={n === null ? 'No finite value is substituted.' : String(n)}>{r.status === 'empty' ? 'Empty cohort' : formatValue(v, exact)}</span>{typeof v === 'object' && v.status.includes('infinity') && <small>Retained infinity</small>}</td>
        <td className="numeric interval">{v === undefined ? 'Not supplied by this output' : intervalText(r.uncertainty?.[metric], exact)}</td><td className="numeric">{r.rows.toLocaleString()} / {r.blocks}</td><td><button className="quiet" aria-expanded={expanded === key} onClick={() => setExpanded(expanded === key ? null : key)} aria-label={`${expanded === key ? 'Close' : 'Details'}: all metrics for ${methodLabel(f, true)}${seed ? ' seed ' + seed : ''}`}>{expanded === key ? 'Close' : 'Details'}</button></td></tr>;
    })}</tbody></table></div><p className="smallprint">Selected aliases identify the Phase06 choice and may duplicate a cap row. They are not additional fits. Empty, infinite and non-applicable outcomes stay visible.</p></div>;
}
export function PairTable({ pairs, metrics }: { pairs: Pair[]; metrics?: string[] }) {
  const { manifest } = useResearch(); const rows = metrics ? pairs.filter(p => metrics.includes(p.metric)) : pairs;
  return <div className="table-scroll" tabIndex={0} role="region" aria-label="Prespecified paired contrasts"><table><caption className="sr-only">Saved paired first-minus-second contrasts. Negative does not mean better for every metric; read its definition and width together.</caption><thead><tr><th>Contrast</th><th>First − second</th><th>Metric</th><th>Difference</th><th>Conditional 95% interval</th></tr></thead><tbody>{rows.map((r, i) => <tr key={i}><th scope="row">{r.contrast.replaceAll('_', ' ')}</th><td><span className="method-name">{methodLabel(r.first, true)}</span><span className="cell-sub">minus {methodLabel(r.second, true)}</span></td><td>{manifest.definitions[r.metric]?.label || r.metric}</td><td className="numeric" data-value={numeric(r.difference) ?? ''}>{formatValue(r.difference)}</td><td className="numeric interval">{intervalText(r.uncertainty)}</td></tr>)}</tbody></table></div>;
}
export function ScalarStat({ label, value, sub, sign = false }: { label: string; value: number | Scalar | undefined; sub: ReactNode; sign?: boolean }) {
  const n = numeric(value); const formatted = formatValue(value);
  return <div className="scalar-stat"><p className="eyebrow">{label}</p><strong data-value={n ?? ''}>{sign && n !== null && n > 0 ? '+' : ''}{formatted}</strong><div>{sub}</div></div>;
}
