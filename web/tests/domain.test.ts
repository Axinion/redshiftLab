import assert from 'node:assert/strict';
import test from 'node:test';
import { formatValue, intervalText, numeric, rowsFor, validateManifest } from '../src/domain.ts';
import type { BenchmarkData, Manifest } from '../src/domain.ts';

test('empty, undefined and infinite metrics never turn into zero', () => {
  assert.equal(numeric(undefined), null); assert.equal(numeric(null), null);
  assert.equal(numeric({ value: null, status: 'positive_infinity' }), null);
  assert.equal(formatValue({ value: null, status: 'positive_infinity' }), '+∞');
  assert.equal(formatValue({ value: null, status: 'negative_infinity' }), '−∞');
  assert.equal(formatValue({ value: null, status: 'undefined' }), 'Undefined');
  assert.equal(formatValue({ value: 0, status: 'finite' }), '0');
  const x = 0.0003177846868585542;
  assert.equal(Number(formatValue({ value: x, status: 'finite' }, true)), x);
});
test('conditional intervals retain infinities and sparse-block status', () => {
  assert.equal(intervalText({ status: 'locked_final_conditional', blocks: 8, interval: [0, { value: null, status: 'positive_infinity' }] }), '[0, +∞]');
  assert.equal(intervalText({ status: 'unavailable_fewer_than_two_blocks', blocks: 1, interval: null }), 'Unavailable: fewer than 2 blocks');
  assert.equal(intervalText({ status: 'undefined_extended_difference', blocks: 8, interval: null }), 'Not estimable');
});
test('fit selection does not pool rows or recompute a seed mean', () => {
  const data = { aggregate: [{ family: 'saved-mean', rows: 9374 }], per_seed: [{ descriptor: { seed: 17 }, rows: 9374 }, { descriptor: { seed: 43 }, rows: 9374 }], paired: [] } as unknown as BenchmarkData;
  assert.deepEqual(rowsFor(data, 'mean'), data.aggregate);
  assert.equal(rowsFor(data, '17').length, 1); assert.equal(rowsFor(data, '17')[0].rows, 9374);
  assert.equal(rowsFor(data, '101').length, 0);
});
test('profile, unknown evidence and wrong frozen lineage are rejected', () => {
  const base = { schema_version: 1, kind: 'phase09_aggregate_export', profile_only: false, evidence_kind: 'measured_locked', object_examples_exported: 0, catalog_value_reads: 0, input_manifests: { source_run: 'f0a0e67de9ca40d484577cdd81151c921711d0de0268d83f6616071ab16350d7' }, cohorts: Array.from({ length: 9 }, (_, i) => ({ id: i === 0 ? 'all' : String(i) })) } as unknown as Manifest;
  assert.doesNotThrow(() => validateManifest(base));
  assert.doesNotThrow(() => validateManifest({ ...base, evidence_kind: 'synthetic_fixture' }));
  assert.throws(() => validateManifest({ ...base, profile_only: true }));
  assert.throws(() => validateManifest({ ...base, evidence_kind: 'demo' as never }));
  assert.throws(() => validateManifest({ ...base, object_examples_exported: 1 }));
  assert.throws(() => validateManifest({ ...base, input_manifests: { source_run: 'changed' } }));
});
