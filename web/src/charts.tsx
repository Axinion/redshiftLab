import { useId, useState } from 'react';
import { formatValue } from './domain';

const COLORS = ['var(--accent)', 'var(--blue)', 'var(--green)', 'var(--purple)', 'var(--ink)'];
export type Series = { name: string; values: number[]; color?: string; dashed?: boolean; low?: number[]; high?: number[] };
export function LineChart({ title, x, series, xLabel, yLabel, zero = false, reference, step = false, leftInset = 72 }: { title: string; x: number[]; series: Series[]; xLabel: string; yLabel: string; zero?: boolean; reference?: number; step?: boolean; leftInset?: number }) {
  const id = useId(); const [active, setActive] = useState<string | null>(null);
  const width = 760, height = 300, left = leftInset, right = 25, top = 26, bottom = 52;
  const all = series.flatMap(s => [...s.values, ...(s.low || []), ...(s.high || [])]);
  let min = Math.min(...all, ...(zero ? [0] : [])), max = Math.max(...all, ...(zero ? [0] : []));
  if (reference !== undefined) { min = Math.min(min, reference); max = Math.max(max, reference); }
  const pad = (max - min || 1) * .09; min = zero && min >= 0 ? 0 : min - pad; max += pad;
  const tx = (v: number) => left + (v - x[0]) / (x.at(-1)! - x[0] || 1) * (width - left - right);
  const ty = (v: number) => height - bottom - (v - min) / (max - min) * (height - top - bottom);
  const path = (values: number[]) => step ? `M${tx(x[0])},${ty(values[0])} ` + values.slice(1).map((v, i) => `H${tx(x[i + 1])} V${ty(v)}`).join(' ') + ` H${tx(x.at(-1)!)}` : values.map((v, i) => `${i ? 'L' : 'M'}${tx(x[i])},${ty(v)}`).join(' ');
  return <figure className="chart">
    <div className="chart-scroll" tabIndex={0} role="region" aria-label={`${title}. Scroll chart horizontally on a narrow screen.`}>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-labelledby={`${id}-title ${id}-desc`}>
        <title id={`${id}-title`}>{title}</title><desc id={`${id}-desc`}>{yLabel} versus {xLabel}. {series.map(s => s.name).join('; ')}. Exact values are available in the data table.</desc>
        {[0, 1, 2, 3, 4].map(i => { const v = min + (max - min) * i / 4; return <g key={i}><line x1={left} y1={ty(v)} x2={width - right} y2={ty(v)} className="grid-line" /><text x={left - 10} y={ty(v) + 5} textAnchor="end" className="axis-text">{Number(v.toPrecision(3))}</text></g>; })}
        {[0, 1, 2, 3, 4, 5].map(i => { const v = x[0] + (x.at(-1)! - x[0]) * i / 5; return <text key={i} x={tx(v)} y={height - bottom + 25} textAnchor="middle" className="axis-text">{Number(v.toPrecision(3))}</text>; })}
        {reference !== undefined && <line x1={left} x2={width - right} y1={ty(reference)} y2={ty(reference)} stroke="var(--muted)" strokeDasharray="5 5" />}
        {series.map((s, i) => <g key={s.name}>
          {s.low && s.high && <path d={`${path(s.high)} ${s.low.map((v, j) => `L${tx(x[s.low!.length - j - 1])},${ty(s.low![s.low!.length - j - 1])}`).join(' ')} Z`} fill={s.color || COLORS[i % COLORS.length]} opacity=".14" />}
          <path d={path(s.values)} fill="none" stroke={s.color || COLORS[i % COLORS.length]} strokeWidth={active === s.name ? 3.5 : 2.4} strokeDasharray={s.dashed ? '6 4' : undefined} tabIndex={0} role="img" aria-label={s.name} onFocus={() => setActive(s.name)} onBlur={() => setActive(null)} onMouseEnter={() => setActive(s.name)} onMouseLeave={() => setActive(null)}><title>{s.name}</title></path>
        </g>)}
        <text x={(left + width - right) / 2} y={height - 6} textAnchor="middle" className="axis-label">{xLabel}</text>
        <text transform={`translate(17 ${(height - bottom + top) / 2}) rotate(-90)`} textAnchor="middle" className="axis-label">{yLabel}</text>
      </svg>
    </div>
    <figcaption className="legend">{series.map((s, i) => <span key={s.name}><i style={{ background: s.color || COLORS[i % COLORS.length] }} />{s.name}{s.low ? ' · pointwise 95% band' : ''}</span>)}</figcaption>
  </figure>;
}

export function BarChart({ title, rows, label, reference }: { title: string; rows: { name: string; value: number; ci?: [number, number] | null; accent?: boolean }[]; label: string; reference?: number }) {
  const id = useId(); const w = 760, left = 240, right = 50, h = 42 * rows.length + 55;
  const values = rows.flatMap(r => [r.value, ...(r.ci || [])]); const min = Math.min(0, ...values), max = Math.max(...values, reference ?? 0, 1e-9) * 1.09;
  const scale = (v: number) => left + (v - min) / (max - min || 1) * (w - left - right);
  return <figure className="chart"><div className="chart-scroll" role="region" tabIndex={0} aria-label={title}>
    <svg viewBox={`0 0 ${w} ${Math.max(95, h)}`} role="img" aria-labelledby={`${id}-title`}>
      <title id={`${id}-title`}>{title}. {label}. Exact values and confidence intervals are in the table.</title>
      {reference !== undefined && <line x1={scale(reference)} x2={scale(reference)} y1={0} y2={h - 45} stroke="var(--muted)" strokeDasharray="4 4" />}
      {rows.map((r, i) => <g key={`${r.name}-${i}`} tabIndex={0} role="img" aria-label={`${r.name}: ${formatValue(r.value)}, ${r.ci ? '95% interval ' + r.ci.join(' to ') : 'interval unavailable'}`}>
        <title>{r.name}: {String(r.value)}{r.ci ? ` [${r.ci.join(', ')}]` : ''}</title>
        <text x={left - 15} y={i * 42 + 24} textAnchor="end" className="axis-text">{r.name}</text>
        <rect x={Math.min(scale(0), scale(r.value))} y={i * 42 + 8} width={Math.max(1, Math.abs(scale(r.value) - scale(0)))} height={23} rx={2} fill={r.accent ? 'var(--accent)' : 'var(--blue)'} opacity={r.accent ? 1 : .8} />
        {r.ci && <><line x1={scale(r.ci[0])} x2={scale(r.ci[1])} y1={i * 42 + 20} y2={i * 42 + 20} stroke="var(--ink)" /><line x1={scale(r.ci[0])} x2={scale(r.ci[0])} y1={i * 42 + 14} y2={i * 42 + 26} stroke="var(--ink)" /><line x1={scale(r.ci[1])} x2={scale(r.ci[1])} y1={i * 42 + 14} y2={i * 42 + 26} stroke="var(--ink)" /></>}
        <text x={Math.min(w - 5, Math.max(scale(r.value), r.ci ? scale(r.ci[1]) : 0) + 10)} y={i * 42 + 24} className="axis-text">{formatValue(r.value)}</text>
      </g>)}
      <text x={(left + w - right) / 2} y={h - 7} textAnchor="middle" className="axis-label">{label}</text>
    </svg>
  </div><figcaption className="chart-note">{title}. Bars show saved values; whiskers show saved conditional 95% intervals where available.</figcaption></figure>;
}
