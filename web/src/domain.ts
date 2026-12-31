export type EvidenceKind = 'measured_locked' | 'synthetic_fixture';
export type Scalar = { value: number | null; status: string };
export type Interval = { status: string; blocks: number; interval: (number | Scalar)[] | null; warning?: string; replicates?: number };
export type Metrics = Record<string, number | Scalar>;
export type Cohort = { id: string; label: string; rows: number; blocks: number };
export type RecordRow = {
  family?: string; cohort: string; rows: number; blocks: number; status: string;
  seeds?: number[]; metrics: Metrics | null; uncertainty: Record<string, Interval> | null;
  seed?: number;
  descriptor?: Descriptor; density_diagnostics?: Record<string, number | number[]>;
};
export type Descriptor = { id: string; feature_set: string; seed: number; condition: string; method: string; kind: string; calibration_variant: string; selected_for_C2?: boolean };
export type Pair = { first: string; second: string; contrast: string; cohort: string; rows: number; blocks: number; metric: string; difference: number | Scalar; uncertainty: Interval };
export type Curve = { family: string; mean_mass: number[]; mean_residual_g: number[]; reference_mass: number[]; reference_g: number[]; direct_reference_g: number[]; mean_prediction_g: number[]; residual_g_pointwise_95: number[][] | null };
export type Manifest = {
  schema_version: number; kind: string; export_id: string; evidence_kind: EvidenceKind; profile_only: boolean;
  source_run: string; source_science_commit: string; source_science_sha256: string; source_created_utc: string;
  feature_sets: string[]; seeds: number[]; cohorts: Cohort[]; pages: string[];
  dataset: { spectroscopy: string; photometry: string; population: string; role: string; test_state: string; support: number[]; source_bins: number; source_edges: number[]; lens_redshifts: number[]; lens_range: number[]; lens_step: number; bootstrap_replicates: number; bootstrap_seed: number; uncertainty: string };
  definitions: Record<string, { label: string; unit: string; definition: string }>;
  files: Record<string, { bytes: number; sha256: string }>;
  input_manifests: Record<string, string>; used_inputs: Record<string, { path: string; sha256: string; input: string; bytes: number }>;
  attribution: { scope: string; transformation: string; desi: string; desi_release: string; legacy: string; legacy_release: string; publication_status: string };
  object_examples_exported: number; catalog_value_reads: number;
};
export type OverviewData = {
  hero_geometry: { lens_redshift: number[]; reference_g: number[]; p1_mean_g: number[]; b1_mean_g: number[] };
  counts: { objects: number; blocks: number; models: number; calibrated_outputs: number; population_estimators: number };
  primary_contrasts: Pair[]; population_contrasts: Pair[]; deferred: string[]; retained_failures: string[]; limitations: string[];
};
export type BenchmarkData = { aggregate: RecordRow[]; per_seed: RecordRow[]; paired: Pair[] };
export type PopulationData = { aggregate: RecordRow[]; per_seed: RecordRow[]; curves: Curve[]; paired: Pair[] };
export type Filters = { feature: string; cohort: string; seed: string };

export function numeric(v: number | Scalar | null | undefined): number | null {
  if (typeof v === 'number') return Number.isFinite(v) ? v : null;
  return v?.status === 'finite' && typeof v.value === 'number' && Number.isFinite(v.value) ? v.value : null;
}
export function formatValue(v: number | Scalar | null | undefined, exact = false): string {
  const n = numeric(v);
  if (n !== null) return exact ? String(n) : new Intl.NumberFormat('en-US', { maximumSignificantDigits: 5 }).format(n);
  if (typeof v === 'object' && v) {
    if (v.status === 'positive_infinity') return '+∞';
    if (v.status === 'negative_infinity') return '−∞';
    if (v.status === 'undefined') return 'Undefined';
  }
  return 'Not supplied';
}
export function intervalText(v: Interval | null | undefined, exact = false): string {
  if (!v?.interval) return v?.status === 'unavailable_fewer_than_two_blocks' ? 'Unavailable: fewer than 2 blocks' : 'Not estimable';
  return `[${formatValue(v.interval[0], exact)}, ${formatValue(v.interval[1], exact)}]`;
}
export function familyOf(row: RecordRow): string {
  if (row.family) return row.family;
  const d = row.descriptor!;
  return `${d.feature_set}/${d.condition}/${d.method}/${d.calibration_variant}`;
}
export function methodLabel(family: string, long = false): string {
  const [, condition, method, variant] = family.split('/');
  const methods: Record<string, string> = { B0: 'B0 · median', B1: 'B1 · nearest neighbours', B2: 'B2 · boosting', B3: 'B3 · quantiles', P1: 'P1 · mixture density', P1_none: 'P1 · unweighted', P1_raw: 'P1 · raw weights', P1_cap5: 'P1 · cap 5', P1_cap20: 'P1 · cap 20', P1_selected: 'P1 · selected alias' };
  const variants: Record<string, string> = { uncalibrated: '', absolute: ' · residual calibration', global: ' · global CQR', group: ' · group CQR', density_stack: ' · stack', point_histogram: ' · points' };
  const base = (methods[method] || method) + (variants[variant] ?? ` · ${variant}`);
  return long ? `${condition === 'random_control' ? 'Random control' : 'Moderate source'} / ${base}` : base;
}
export function rowsFor(data: BenchmarkData, seed: string): RecordRow[] {
  return seed === 'mean' ? data.aggregate : data.per_seed.filter(r => String(r.descriptor?.seed) === seed);
}
export function cohortSlug(cohort: string) { return cohort.replaceAll(':', '_'); }
export function percent(v: number | Scalar | undefined) {
  const n = numeric(v); return n === null ? formatValue(v) : `${(100 * n).toFixed(2)}%`;
}
export function validateManifest(m: Manifest) {
  if (m.schema_version !== 1 || m.kind !== 'phase09_aggregate_export' || m.profile_only || !['measured_locked', 'synthetic_fixture'].includes(m.evidence_kind)) throw new Error('This is not a complete supported research export.');
  if (m.input_manifests.source_run !== 'f0a0e67de9ca40d484577cdd81151c921711d0de0268d83f6616071ab16350d7') throw new Error('The frozen final-run identity does not match this explorer.');
  if (m.object_examples_exported !== 0 || m.catalog_value_reads !== 0) throw new Error('Only aggregate-only exports are supported.');
  if (m.cohorts.length !== 9 || !m.cohorts.some(c => c.id === 'all')) throw new Error('The frozen cohort registry is incomplete.');
}
