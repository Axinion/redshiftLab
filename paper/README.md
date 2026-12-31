# Manuscript source and exact supplements

The editable source is manuscript.template.md plus references.json/references.bib. The generated manuscript.md and claim_ledger.json are the selected Phase10 text/data projection. The final reviewed PDF is the local `output/pdf/redshiftlab-manuscript.pdf` (selected renderingv3); previous PDF/manuscript generations remain under output/pdf and artifacts/phase10. It is a16-page author-review candidate, with18 verified primary references,55 traced scalar records and11 byte-identical original figure files (ten embedded figure captions).

Full exact tables are in `artifacts/phase10/manuscript-v4/tables/` and the local reviewer supplement. They contain13,622 individual-metric rows,4,795 individual paired rows,12,100 population-metric rows and560 population paired rows, including every frozen seed/cohort and explicit empty/infinite statuses. These are aggregate performance records, not individual galaxies. Root tables/ supplies compact role/cohort counts. Original figure bytes and claim sources are hash-bound; no new catalog plotting or fitting occurs.

Generate a new immutable text/table projection from the local frozen aggregate export:

```bash
.venv/bin/python scripts/phase10_manuscript.py --output artifacts/phase10/manuscript-user-review-v1
.venv/bin/python scripts/phase10_validate_manuscript.py --manuscript artifacts/phase10/manuscript-user-review-v1 --receipt artifacts/phase10/manuscript-user-review-v1-validation.json
```

Use the bundled PDF Python or an independently provisioned ReportLab environment to run scripts/render_manuscript.py with `--source` and a new `--output` PDF. SOURCE_DATE_EPOCH1798675200 normalizes metadata to the actual2026-12-31 candidate day, not a publication date. Render/check all pages after any meaningful edit. The selected projection and PDF each rebuild byte-identically in the Phase10 audit. No clean external acquisition/retraining or independent human validation is implied.

Before publication, insert/review the full applicable official survey acknowledgments, complete human scientific review and choose manuscript distribution/submission rights. The current acknowledgments are an original paraphrased credit and explicit review condition, not claimed full compliance. The code's author-approved MIT license does not relicense survey inputs. See LICENSE.md, release/ATTRIBUTION.md, docs/reproducibility.md and the Phase10 gate record. No DOI or public posting is fabricated.
