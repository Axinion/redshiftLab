"""Bounded offline completion of the explicitly authorized Phase03 acceptance gate."""

import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

root = Path(__file__).resolve().parents[3]
artifacts = root / "artifacts/phase03_fits05"
raw = root / "data/raw"
start = json.loads((raw / "phase03-fits-frame-v1-start/manifest.json").read_text())
deadline = datetime.fromisoformat(start["created_utc"]).timestamp() + 7200 + 60
os.environ.update(
    REDSHIFTLAB_OFFLINE="1",
    MPLCONFIGDIR=str(root / ".cache/matplotlib"),
    XDG_CACHE_HOME=str(root / ".cache"),
)
frame = raw / "phase03-fits-frame-v3"
print("Awaiting completed immutable frame; subsequent operations are strictly offline.", flush=True)
while not (frame / "manifest.json").exists():
    if list(raw.glob("phase03-fits-frame-v3-halt*")):
        raise SystemExit("Acquisition halted: preserve failure; no partial-frame split.")
    if time.time() >= deadline:
        raise SystemExit("Original bounded acquisition window expired; no frame/split invented.")
    time.sleep(10)
steps = [
    (
        "split.log",
        [
            ".venv/bin/redshiftlab",
            "split",
            "--input",
            str(frame),
            "--config",
            "configs/phase03_split.json",
            "--execute",
        ],
    ),
    ("validation.log", [".venv/bin/python", "research/evidence/phase03_fits05/validate.py"]),
]
for name, command in steps:
    print("Starting offline acceptance step:", name, flush=True)
    with (artifacts / name).open("xb") as log:
        result = subprocess.run(
            command, cwd=root, stdout=log, stderr=subprocess.STDOUT, timeout=900
        )
    if result.returncode:
        raise SystemExit(f"Acceptance step failed ({result.returncode}): {name}; log retained")
    print("Passed offline acceptance step:", name, flush=True)
print("Phase03 acceptance computation complete; no later-phase command executed.", flush=True)
