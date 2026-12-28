# GitHub source snapshot

The researcher authorized committing and pushing the completed project through Phase04 to [Axinion/redshiftLab](https://github.com/Axinion/redshiftLab). This is source version control, not authorization to start Phase05 or release a survey subset/model catalog.

The repository includes source code, the dependency lock, synthetic fixtures/tests, configurations, the unchanged master specification, protocols, phase handoffs and bounded research evidence summaries. Local `data/`, `artifacts/`, virtual environments, caches, credentials and large `preservation_before.json` inventories are ignored. Those inventories and all original acquisition/failure/model outputs remain unchanged in the local research archive. No survey tables or model checkpoints are uploaded.

A fresh clone supports dependency setup and synthetic offline tests. Actual-data replay commands in the phase handoffs additionally require the complete local data/artifact archive and its large preservation inventories. Links to those ignored local paths describe existing research outputs; they are not downloadable GitHub files. No public dataset release or fresh-clone real-data reproduction is claimed.

The original project lived as an untracked folder inside a shared Git workspace. User authorization now permits a dedicated Git repository in `RedshiftLab/`; unrelated sibling projects and the parent repository are excluded. The repository was confirmed empty before its initial upload. The connected GitHub integration returned403 for its initial write, despite repository metadata reporting push permission. The first restricted-network CLI check reported an invalid session; a network-enabled check then verified the existing Axinion keyring session. Publication uses native Git push with that existing session. No credentials are copied into files or remote URLs.

The scientific acceptance manifests retain their original pre-Git source hashes and commit metadata. They are historical evidence and are not rewritten to invent a retrospective commit association. Subsequent run manifests can identify the new Git history normally.

The source-only export passed all120 offline tests in56.77s without the ignored research archive. Lint/format and staged-byte checks also pass. Git attributes preserve the master and synthetic CSV byte streams. The [publication preflight](../research/evidence/github_publication/preflight.json) records these checks and the retained access/tooling failures.
