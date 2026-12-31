import type { Manifest } from './domain';
import { validateManifest } from './domain';

export const DATA_ROOT = `${import.meta.env.BASE_URL}research/phase09-v2/`;
const cache = new Map<string, Promise<unknown>>();
export async function manifestData(): Promise<Manifest> {
  const response = await fetch(`${DATA_ROOT}manifest.json`, { cache: 'no-cache' });
  if (!response.ok) throw new Error('The frozen aggregate export is unavailable. Generate it with export-web before serving the explorer.');
  const result = await response.json(); validateManifest(result); return result;
}
export function loadData<T>(name: string, manifest: Manifest): Promise<T> {
  const entry = manifest.files[name];
  if (!entry || name.includes('..') || name.startsWith('/')) return Promise.reject(new Error('The requested aggregate is not in the frozen manifest.'));
  const key = `${manifest.evidence_kind}/${entry.sha256}/${name}`;
  if (!cache.has(key)) {
    const promise = (async () => {
      const response = await fetch(DATA_ROOT + name);
      if (!response.ok) throw new Error(`This frozen view could not be loaded (${response.status}).`);
      const bytes = await response.arrayBuffer();
      const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))).map(b => b.toString(16).padStart(2, '0')).join('');
      if (digest !== entry.sha256 || bytes.byteLength !== entry.bytes) throw new Error('Aggregate integrity check failed. The view is withheld.');
      const result = JSON.parse(new TextDecoder().decode(bytes));
      if (result.evidence_kind !== manifest.evidence_kind || result.export_id !== manifest.export_id || JSON.stringify(result.provenance) !== JSON.stringify(manifest.input_manifests)) throw new Error('Mixed evidence or provenance detected. The view is withheld.');
      return result.data;
    })();
    cache.set(key, promise); promise.catch(() => cache.delete(key));
  }
  return cache.get(key) as Promise<T>;
}
