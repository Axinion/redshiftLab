# RedshiftLab research explorer

Static React/TypeScript/Vite presentation of the accepted Phase08 aggregate results. This is a local research preview. It performs no model inference, catalog access, fitting, bootstrap or scientific re-evaluation. Seven views cover the question, sampled survey lineage, model benchmark, calibration, selection shift, population/geometry and reproducibility. See [Phase09 handoff](../docs/phase09.md) and [protocol](../research/phase09_protocol.md).

Use the existing Node26 environment and exact npm lock. From the repository root:

```bash
# Inspect first; this does not export anything.
.venv/bin/redshiftlab export-web --config configs/phase09.json
# Requires the verified local scientific archive. Existing outputs are immutable.
.venv/bin/redshiftlab export-web --config configs/phase09.json --execute
cd web
npm ci --ignore-scripts --cache ../.cache/npm
npm test
npm run build
npm run preview -- --port 4173
```

Open http://127.0.0.1:4173/. The build uses relative paths, hash routes, local fonts and native SVG; it needs an HTTP server rather than opening index.html directly. No backend, external runtime API, analytics, hosting account or paid service is required. `npm ci` needs either the populated npm cache or registry access. Real aggregate files are intentionally absent from source control; a source-only clone cannot fabricate them or build a measured-results site without its frozen archive. Tests for scalar/status handling remain independent of that archive.

Only `public/research/phase09-v2` is copied into `dist`; the earlier v1 export remains in the local archive. The exporter copies allowlisted aggregates, primary curves, figures and configs. No object IDs, object examples, per-object predictions or catalog rows are distributed. Every requested JSON packet is checked against manifest bytes/SHA256 and evidence/provenance identity. This detects accidental corruption, not a cryptographically authenticated publisher identity. Loading, missing, corrupt and empty states withhold unavailable values. Synthetic engineering packets have a persistent banner/title and disabled downloads; mixed evidence is rejected.

Fixed selectors change only which saved values are displayed. The fit mean preserves the saved mean of nonlinear per-seed metrics. Infinities, unsupported scores and empty cohorts stay distinct from zero. n(z) is a piecewise-constant density with a normalized mass table. The displayed mean g curve averages three saved g vectors; population metrics and paired bands are the original frozen values. Seeds are not additional skies. Exact tables and downloads accompany the charts.

For browser checks, keep the preview running and use:

```bash
RUN_ID=browser-review-new npm run test:browser
```

The run ID must be new. The harness uses installed Chrome in a fresh isolated profile, Playwright and axe-core. Override `CHROME_PATH` or `TEST_BASE_URL` if needed. It audits all seven views in four viewport/theme combinations, exact browser values, keyboard focus/navigation, empty/error/loading states, lazy payloads and synthetic-label enforcement. Browser artifacts stay under `artifacts/phase09/`. This is Chromium testing, not a claim of Safari/Firefox or assistive-technology certification.

Data-source attribution links and transformations are shown in the site. Public deployment, survey/model redistribution, full publication acknowledgments, project licensing, CITATION/DOI and manuscript/release work remain outside Phase09. Third-party package license notices are generated in `dist/.vite/license.md`; they do not license RedshiftLab itself.
