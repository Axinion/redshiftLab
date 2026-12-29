"""Inspect retained interval geometry without reading any scientific labels."""

import json
from pathlib import Path

import numpy as np

from redshiftlab.provenance import json_bytes, utc_now

ROOT = Path(__file__).resolve().parents[3]


def main():
    run = ROOT / "artifacts/phase06-calibration-v1"
    records = json.loads((run / "validation_records.json").read_text())
    audit = []
    for record in records:
        cell = run / f"F1_{record['seed']}"
        path = cell / f"{record['condition']}_{record['variant']}_validation.npz"
        with np.load(path, allow_pickle=False) as f:
            a = f["intervals"]
            assert a.shape == (9017, 3, 2)
            assert not np.isnan(a).any() and np.all(a[:, :, 0] <= a[:, :, 1])
            item = {k: record[k] for k in ("seed", "condition", "variant", "method")}
            item.update(
                rows=len(a),
                empty_intervals=0,
                nan_endpoints=0,
                unbounded_intervals=int(np.isinf(a).any(axis=2).sum()),
                nonnested_rows=int(
                    np.sum(
                        np.any((a[:, 1:, 0] > a[:, :-1, 0]) | (a[:, 1:, 1] < a[:, :-1, 1]), axis=1)
                    )
                ),
                global_fallback_rows=int(f["global_fallback"].sum()),
            )
            if record["variant"] in ("global", "group"):
                with np.load(
                    cell / f"{record['condition']}_raw_validation.npz", allow_pickle=False
                ) as raw:
                    np.testing.assert_array_equal(f["target_id"], raw["target_id"])
                    assert np.all(a[:, :, 0] <= raw["intervals"][:, :, 0])
                    assert np.all(a[:, :, 1] >= raw["intervals"][:, :, 1])
                item["nonnegative_CQR_never_shrinks_raw"] = True
            audit.append(item)
    value = {
        "created_utc": utc_now(),
        "records": audit,
        "scope": "Per-level interval validity and nesting diagnostic; no repair or refit. "
        "Separate-level CQR does not promise nesting across nominal levels.",
    }
    (ROOT / "artifacts/phase06-review-v1/interval_audit.json").open("xb").write(json_bytes(value))
    print(
        json.dumps(
            {
                "status": "passed",
                "records": len(audit),
                "nonnested_rows_total": sum(r["nonnested_rows"] for r in audit),
            }
        )
    )


if __name__ == "__main__":
    main()
