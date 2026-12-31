import { useState } from 'react';
import { useData, useResearch } from '../context';
import { BarChart } from '../charts';
import { ContextStrip, Definition, Download, MetricPicker, MetricTable, Note, PageTitle, PairTable, Panel, State } from '../components';
import { cohortSlug, familyOf, methodLabel, numeric, rowsFor } from '../domain';
import type { BenchmarkData } from '../domain';

const CHOICES = ['crps', 'normalized_rmse', 'nmad', 'median_normalized_bias', 'mean_normalized_bias', 'raw_redshift_rmse', 'catastrophic_fraction_0.15', 'catastrophic_fraction_0.10', 'common_density_nll', 'bin_mass_nll', 'native_continuous_nll', 'raw_mean_pinball_loss', 'raw_crossing_fraction', 'coverage_68', 'coverage_90', 'coverage_95', 'absolute_coverage_deviation_90', 'mean_width_68', 'mean_width_90', 'mean_width_95', 'native_coverage_90', 'native_mean_width_90', 'native_absolute_coverage_deviation_90'];
type RuntimeData = { run: { elapsed_seconds: number; rows: number }; hardware: { process_peak_rss_bytes: number; machine: string; backend: string }; inference: { id: string; seconds: number }[] };
export default function Benchmark() {
  const { manifest, filters } = useResearch(); const [metric, setMetric] = useState('crps'); const [condition, setCondition] = useState('both');
  const path = `benchmark/${filters.feature}/${cohortSlug(filters.cohort)}.json`;
  const data = useData<BenchmarkData>(path); const runtime = useData<RuntimeData>('runtime.json');
  const cohort = manifest.cohorts.find(c => c.id === filters.cohort)!;
  if (!data.data) return <State error={data.error} retry={data.retry} />;
  const rows = rowsFor(data.data, filters.seed).filter(r => condition === 'both' || familyOf(r).split('/')[1] === condition);
  const chart = rows.filter(r => numeric(r.metrics?.[metric]) !== null && !familyOf(r).includes('P1_selected')).map(r => {
    const ci = r.uncertainty?.[metric]?.interval; const a = ci ? numeric(ci[0]) : null, b = ci ? numeric(ci[1]) : null;
    const parts = familyOf(r).split('/');
    const short = parts[2].replace('P1_none', 'P1 unweighted').replace('P1_', 'P1 ');
    return { name: `${parts[1] === 'random_control' ? 'Control' : 'Shift'} / ${short}${parts[3] === 'uncalibrated' ? '' : ' ' + parts[3]}`, value: numeric(r.metrics![metric])!, ci: a !== null && b !== null ? [a, b] as [number, number] : null };
  });
  const infinity = rows.some(r => typeof r.metrics?.[metric] === 'object' && (r.metrics[metric] as { status: string }).status.includes('infinity'));
  return <><PageTitle number="03" title="The benchmark, without a winner badge.">Compare the fixed outputs on identical test objects. Scores, interval widths and downstream errors answer different questions.</PageTitle><ContextStrip />
    <Panel><div className="panel-controls"><MetricPicker value={metric} onChange={setMetric} choices={CHOICES} /><label className="field"><span>Source condition</span><select aria-label="Source condition" value={condition} onChange={e => setCondition(e.target.value)}><option value="both">Both frozen conditions</option><option value="random_control">Random control</option><option value="moderate">Moderate source shift</option></select></label></div><Definition metric={metric} />
      {!cohort.rows ? <State empty /> : <><BarChart title={`${manifest.definitions[metric]?.label || metric}: frozen model comparisons`} rows={chart} label={manifest.definitions[metric]?.unit || 'Saved value'} reference={metric.startsWith('coverage_') ? Number(metric.split('_')[1]) / 100 : undefined} />{infinity && <Note warning>Infinite likelihood outcomes are retained in the table. The chart draws finite values only; no epsilon or substitute score is used.</Note>}<p className="smallprint">Frozen order, not a score-sorted ranking. Selected aliases appear in the table; physical fits are drawn once. Point-only and interval-only outputs do not acquire a PDF score.</p></>}
      <MetricTable rows={rows} metric={metric} /><Download file={path}>Download these exact records and paired contrasts</Download></Panel>
    <Panel eyebrow="PAIRED COMPARISONS" title="First minus second, on the same skies."><PairTable pairs={data.data.paired.filter(p => ['C1_moderate', 'C2', 'C4'].includes(p.contrast))} metrics={[metric]} /><p className="smallprint">Saved paired block intervals, with nonlinear metrics computed before the seed mean. “Not estimable” is retained when the extended-real difference is undefined.</p></Panel>
    {runtime.data && <Panel eyebrow="COMPUTE CONTEXT" title="A bounded CPU reference."><div className="resource-strip"><div><strong>{runtime.data.run.elapsed_seconds.toFixed(2)} s</strong><span>entire locked evaluation</span></div><div><strong>{(runtime.data.hardware.process_peak_rss_bytes / 1e6).toFixed(1)} MB</strong><span>peak process RSS</span></div><div><strong>1 thread</strong><span>{runtime.data.hardware.machine} · {runtime.data.hardware.backend}</span></div></div><details className="disclosure"><summary>Inspect saved inference timings</summary><p>Every timing below is for the full {runtime.data.run.rows.toLocaleString()}-object test set, regardless of the current cohort. These are inference timings, not training or serving benchmarks.</p><div className="table-scroll short-table" tabIndex={0} role="region" aria-label="Saved full-test inference timings"><table><thead><tr><th>Frozen fit</th><th>Inference seconds</th></tr></thead><tbody>{runtime.data.inference.filter(r => r.id.startsWith(filters.feature + '_')).map(r => <tr key={r.id}><th scope="row" className="mono">{r.id}</th><td className="numeric">{String(r.seconds)}</td></tr>)}</tbody></table></div></details><Download file="runtime.json">Download timing and hardware metadata</Download></Panel>}
    <Note warning>These intervals condition on frozen fits. They do not include retraining, unknown spectroscopic selection or external-survey uncertainty. No cap or model is selected here.</Note>
  </>;
}
