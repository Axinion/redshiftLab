"""Bounded no-refit diagnostic replay; original campaign deadline stays fixed."""

import argparse
import json
from pathlib import Path

from redshiftlab.models.probabilistic import repair_density_diagnostics

ROOT = Path(__file__).resolve().parents[3]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            repair_density_diagnostics(
                ROOT / "configs/phase05_diagnostic_repair.json", ROOT, execute=args.execute
            ),
            indent=2,
        )
    )
