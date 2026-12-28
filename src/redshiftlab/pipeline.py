"""Phase 02 physics, identity audit, development EDA, and offline reproduction."""

import json
import re
import shutil
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from astropy import units as u
from astropy_healpix import HEALPix

from redshiftlab.data.pilot import load_pilot
from redshiftlab.data.quality import RELEASE_PHOTSYS, quality_audit
from redshiftlab.data.schema import BANDS, read_csv
from redshiftlab.errors import RedshiftLabError
from redshiftlab.features.physics import physical_photometry
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.provenance import digest, json_bytes, read_bounded, runtime_context, verify_bundle


def _photometry(rows):
    arrays = {
        f"{p}_{b}": np.asarray([r[f"{p}_{b}"] for r in rows], dtype=float)
        for b in BANDS
        for p in ("flux", "ivar", "mw_transmission")
    }
    # WISE contamination masks invalidate that band's measurement, never the row.
    for band, bit in (("w1", 8), ("w2", 9)):
        invalid = np.asarray(
            [
                r.get(f"wisemask_{band}") is None
                or r[f"wisemask_{band}"] != 0
                or r.get("maskbits") is None
                or (r["maskbits"] & (1 << bit)) != 0
                for r in rows
            ]
        )
        arrays[f"ivar_{band}"][invalid] = np.nan
    return arrays


def _raw_table(rows, fields):
    types = {
        "int64": pa.int64(),
        "float64": pa.float64(),
        "boolean": pa.bool_(),
        "string": pa.string(),
    }
    return pa.Table.from_arrays(
        [pa.array([r[f["name"]] for r in rows], type=types[f["dtype"]]) for f in fields],
        names=[f["name"] for f in fields],
    )


def _summarize(rows, physical, flags, report):
    report = dict(report)
    reference = flags["reference_selected"]
    report["measurement_counts"] = {
        b: {
            "negative_raw_flux": int(
                sum(
                    bool(
                        r[f"flux_{b}"] is not None
                        and np.isfinite(r[f"flux_{b}"])
                        and r[f"flux_{b}"] < 0
                    )
                    for r in rows
                )
            ),
            "invalid_or_masked": int((~physical[f"valid_{b}"]).sum()),
            "nonpositive_valid_flux": int(
                (physical[f"valid_{b}"] & physical[f"nonpositive_flux_{b}"]).sum()
            ),
            "reference_invalid_or_masked": int((reference & ~physical[f"valid_{b}"]).sum()),
        }
        for b in BANDS
    }
    report["reference_photometric_system_counts"] = dict(
        Counter(
            RELEASE_PHOTSYS.get(r["release"], "unknown")
            for r, keep in zip(rows, reference, strict=True)
            if keep
        )
    )
    report["reference_program_counts"] = dict(
        Counter(r["program"] for r, keep in zip(rows, reference, strict=True) if keep)
    )
    report["reference_membership_counts"] = {
        k: int((reference & flags[k]).sum()) for k in ("is_bgs", "is_lrg", "is_elg")
    }
    z = np.asarray([r["z_spec"] for r in rows], dtype=float)
    counts, edges = np.histogram(z[reference], bins=np.linspace(0.001, 1.5, 31))
    report["development_redshift_histogram"] = {"edges": edges.tolist(), "counts": counts.tolist()}
    report["scientific_status"] = (
        "Engineering/selection diagnostics on exposed pilot only; no models"
    )
    return report


def _exposure(rows, index, root):
    hp = HEALPix(nside=8, order="nested", frame="icrs")
    sky = set(index["queried_development_pixels"])
    coordinates, earlier_ids, earlier_imaging_ids = [], set(), set()
    for r in rows:
        if (
            r["ra_deg"] is not None
            and r["dec_deg"] is not None
            and np.isfinite(r["ra_deg"])
            and np.isfinite(r["dec_deg"])
            and 0 <= r["ra_deg"] < 360
            and -90 <= r["dec_deg"] <= 90
        ):
            coordinates.append((r["ra_deg"], r["dec_deg"]))
    earlier_bundles = []
    for path in sorted((root / "data/raw").glob("*/manifest.json")):
        m = json.loads(read_bounded(path, 65536))
        if m.get("status") != "success" or m.get("kind") not in {
            "catalog_probe",
            "pilot_grammar_check",
        }:
            continue
        verify_bundle(path.parent)
        _, probe = read_csv(
            (path.parent / "response.csv").read_bytes(), max_bytes=2097152, max_rows=100
        )
        earlier_bundles.append(
            {"bundle": path.parent.name, "manifest_sha256": digest(path.read_bytes())}
        )
        for r in probe:
            earlier_ids.add(int(r["target_id"]))
            if r.get("ls_id"):
                earlier_imaging_ids.add(int(r["ls_id"]))
            coordinates.append((float(r["ra_deg"]), float(r["dec_deg"])))
    if coordinates:
        ra, dec = np.asarray(coordinates).T
        sky.update(int(v) for v in hp.lonlat_to_healpix(ra * u.deg, dec * u.deg))
    return {
        "role": "pilot_development_exposed",
        "nside": 8,
        "order": "nested",
        "excluded_from_future_final_test_pixels": sorted(sky),
        "pilot_target_ids_sha256": digest(json_bytes(sorted(r["target_id"] for r in rows))),
        "earlier_probe_target_ids": sorted(earlier_ids),
        "earlier_probe_imaging_ids": sorted(earlier_imaging_ids),
        "pilot_identity_denylist": "exposed_identity_keys.parquet",
        "earlier_probe_bundles": earlier_bundles,
        "policy": "Exclude every queried coarse sky block, exposed position, "
        "and every target/imaging key "
        "in the denylist and earlier-probe lists; "
        "a later NSIDE16 split must exclude all four children. No final split exists.",
    }


def _plot(rows, physical, flags, destination):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    reference = flags["reference_selected"]
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), constrained_layout=True)
    z = np.asarray([r["z_spec"] for r in rows], dtype=float)
    axes[0, 0].hist(z[reference], bins=np.linspace(0.001, 1.5, 31), histtype="step")
    axes[0, 0].set(xlabel="Spectroscopic z", ylabel="Pilot reference count")
    mag_r = physical["mag_r"][reference]
    mag_r = mag_r[np.isfinite(mag_r)]
    if len(mag_r):
        axes[0, 1].hist(mag_r, bins=35, histtype="step")
    else:
        axes[0, 1].text(0.5, 0.5, "No positive valid r flux", ha="center")
    axes[0, 1].set(xlabel="Extinction-corrected r (AB mag; positive flux)", ylabel="Count")
    for band in ("g", "r", "z"):
        snr = physical[f"snr_{band}"][reference]
        axes[1, 0].hist(np.arcsinh(snr), bins=40, histtype="step", label=band)
    axes[1, 0].set(xlabel="asinh(signed SNR)", ylabel="Count")
    axes[1, 0].legend()
    coords = [(r["ra_deg"], r["dec_deg"]) for r, keep in zip(rows, reference, strict=True) if keep]
    if coords:
        ra, dec = np.asarray(coords).T
        axes[1, 1].scatter(ra, dec, s=2, alpha=0.35, rasterized=True)
    axes[1, 1].set(xlabel="RA (deg)", ylabel="Dec (deg)", xlim=(0, 360), ylim=(-90, 90))
    fig.suptitle("RedshiftLab Phase 02 — exposed convenience pilot; not survey representative")
    fig.savefig(destination, dpi=140, metadata={"Software": "RedshiftLab Phase02"})
    plt.close(fig)


def _write(path, value):
    with path.open("xb") as f:
        f.write(json_bytes(value))


def prepare(bundle: Path, root: Path, run_id: str, *, execute=False) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
        raise RedshiftLabError("Invalid processed run-id")
    if not execute:
        return {
            "status": "dry_run",
            "input": str(bundle),
            "output": str(root / "data/processed" / run_id),
            "scope": "Pilot physics/QA/EDA only; no core split or model",
        }
    started = time.monotonic()
    rows, index = load_pilot(bundle)
    first_batch = json.loads((bundle / "batches.json").read_text())[0]["bundle"]
    mapping = json.loads((bundle.parent / first_batch / "mapping.json").read_text())
    measurements = _photometry(rows)
    physical = physical_photometry(measurements)
    cfg = json.loads((bundle / "config.json").read_text())
    flags, report = quality_audit(rows, physical, z_min=cfg["z_min"], z_max=cfg["z_max"])
    report = _summarize(rows, physical, flags, report)
    report["acquisition"] = {
        "status": index["status"],
        "requested_rows": index["requested_row_cap"],
        "actual_rows": len(rows),
        "complete_cap": index["complete_cap"],
    }
    reference = flags["reference_selected"]
    if not np.any(reference):
        raise RedshiftLabError("No reference-quality rows; gate cannot pass")
    selected_ids = [r["target_id"] for r, keep in zip(rows, reference, strict=True) if keep]
    selected = {k: v[reference] for k, v in measurements.items()}
    output = root / "data/processed" / run_id
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir()  # Exclusive: processed runs are immutable, too.
    try:
        raw = _raw_table(rows, mapping)
        pq.write_table(raw, output / "raw_canonical.parquet", compression="zstd")
        physics = pa.table(
            {"target_id": pa.array([r["target_id"] for r in rows], type=pa.int64()), **physical}
        )
        pq.write_table(physics, output / "physical.parquet", compression="zstd")
        ref_index = np.full(len(rows), -1, dtype=np.int64)
        ref_index[reference] = np.arange(int(reference.sum()))
        ledger = pa.table(
            {
                "target_id": raw["target_id"],
                "ls_id": raw["ls_id"],
                "release": raw["release"],
                "reference_row_index": ref_index,
                "photsys": [RELEASE_PHOTSYS.get(r["release"], "unknown") for r in rows],
                **flags,
            }
        )
        pq.write_table(ledger, output / "identity_quality.parquet", compression="zstd")
        pq.write_table(
            pa.table({"target_id": pa.array(selected_ids, type=pa.int64())}),
            output / "reference_ids.parquet",
            compression="zstd",
        )
        report["feature_sets"] = {}
        for feature_set in ("F0", "F1", "F2"):
            pre = PhotometryPreprocessor(feature_set).fit(
                selected, fit_ids=selected_ids, role="pilot_development"
            )
            matrix = pre.transform(selected, role="pilot_development")
            pre.save(output / f"preprocess_{feature_set}.json")
            pq.write_table(
                pa.table({name: matrix[:, j] for j, name in enumerate(pre.state["feature_names"])}),
                output / f"features_{feature_set}.parquet",
                compression="zstd",
            )
            report["feature_sets"][feature_set] = {
                "rows": len(matrix),
                "columns": matrix.shape[1],
                "dtype": "float32",
                "all_finite": bool(np.all(np.isfinite(matrix))),
                "fit_role": "pilot_development",
                "softening_fallback_bands": pre.state["softening_fallback_bands"],
                "all_missing_features": pre.state["all_missing_features"],
            }
        pq.write_table(
            raw.select(["target_id", "ls_id", "release", "brickid", "brick_objid"]),
            output / "exposed_identity_keys.parquet",
            compression="zstd",
        )
        _write(output / "audit.json", report)
        _write(output / "development_exposure.json", _exposure(rows, index, root))
        _plot(rows, physical, flags, output / "pilot_eda.png")
        runtime = runtime_context(root)
        _write(
            output / "resources.json",
            {
                "elapsed_seconds": time.monotonic() - started,
                "runtime": runtime,
                "workers": 1,
                "row_count": len(rows),
                "free_disk_bytes": shutil.disk_usage(root).free,
                "data_artifact_bytes_before_manifest": sum(
                    p.stat().st_size
                    for d in (root / "data", root / "artifacts")
                    if d.exists()
                    for p in d.rglob("*")
                    if p.is_file()
                ),
            },
        )
        files = {
            p.name: {"bytes": p.stat().st_size, "sha256": digest(p.read_bytes())}
            for p in sorted(output.iterdir())
            if p.is_file()
        }
        manifest = {
            "manifest_version": 2,
            "kind": "physics_pilot",
            "status": "success",
            "run_id": run_id,
            "raw_index_bundle": "../../raw/" + bundle.name,
            "raw_index_manifest_sha256": digest((bundle / "manifest.json").read_bytes()),
            "row_count": len(rows),
            "reference_rows": len(selected_ids),
            "raw_pilot_status": index["status"],
            "files": files,
            "runtime": runtime,
            "scope": "Pilot development only; no core transform or model",
        }
        _write(output / "manifest.json", manifest)
    except BaseException:
        shutil.rmtree(output)
        raise
    return {
        "status": "success",
        "bundle": str(output),
        "raw_rows": len(rows),
        "reference_rows": len(selected_ids),
        "raw_pilot_status": index["status"],
        "scope": manifest["scope"],
    }


def reproduce(bundle: Path) -> dict:
    manifest = json.loads(read_bounded(bundle / "manifest.json", 65536))
    if (manifest.get("manifest_version"), manifest.get("kind"), manifest.get("status")) != (
        2,
        "physics_pilot",
        "success",
    ):
        raise RedshiftLabError("Not a completed physics pilot")
    if not 1 <= len(manifest["files"]) <= 24:
        raise RedshiftLabError("Unexpected physics inventory")
    total = 0
    for name, entry in manifest["files"].items():
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name == "manifest.json":
            raise RedshiftLabError("Unsafe physics artifact path")
        body = read_bounded(bundle / name, 32 * 1024 * 1024)
        total += len(body)
        if (len(body), digest(body)) != (entry["bytes"], entry["sha256"]):
            raise RedshiftLabError(f"Physics artifact hash mismatch: {name}")
    if total > 128 * 1024 * 1024:
        raise RedshiftLabError("Unexpected physics bundle size")
    raw_bundle = (bundle / manifest["raw_index_bundle"]).resolve()
    if digest((raw_bundle / "manifest.json").read_bytes()) != manifest["raw_index_manifest_sha256"]:
        raise RedshiftLabError("Raw index provenance mismatch")
    rows, index = load_pilot(raw_bundle)
    first_batch = json.loads((raw_bundle / "batches.json").read_text())[0]["bundle"]
    fields = json.loads((raw_bundle.parent / first_batch / "mapping.json").read_text())
    if not _raw_table(rows, fields).equals(pq.read_table(bundle / "raw_canonical.parquet")):
        # Arrow treats IEEE NaN as unequal; compare exact serialized column values below if needed.
        saved = pq.read_table(bundle / "raw_canonical.parquet")
        fresh = _raw_table(rows, fields)
        for name in fresh.column_names:
            a, b = fresh[name].to_pylist(), saved[name].to_pylist()
            if len(a) != len(b) or any(
                x != y
                and not (
                    isinstance(x, float) and isinstance(y, float) and np.isnan(x) and np.isnan(y)
                )
                for x, y in zip(a, b, strict=True)
            ):
                raise RedshiftLabError("Canonical raw reproduction mismatch")
    if (
        not _raw_table(rows, fields)
        .select(["target_id", "ls_id", "release", "brickid", "brick_objid"])
        .equals(pq.read_table(bundle / "exposed_identity_keys.parquet"))
    ):
        raise RedshiftLabError("Exposed identity denylist reproduction mismatch")
    measurements = _photometry(rows)
    physical = physical_photometry(measurements)
    saved_physical = pq.read_table(bundle / "physical.parquet")
    if saved_physical["target_id"].to_pylist() != [r["target_id"] for r in rows]:
        raise RedshiftLabError("Physical identity mismatch")
    for name, values in physical.items():
        if not np.array_equal(values, saved_physical[name].to_numpy(), equal_nan=True):
            raise RedshiftLabError(f"Physical reproduction mismatch: {name}")
    cfg = json.loads((raw_bundle / "config.json").read_text())
    flags, report = quality_audit(rows, physical, z_min=cfg["z_min"], z_max=cfg["z_max"])
    report = _summarize(rows, physical, flags, report)
    report["acquisition"] = {
        "status": index["status"],
        "requested_rows": index["requested_row_cap"],
        "actual_rows": len(rows),
        "complete_cap": index["complete_cap"],
    }
    saved_report = json.loads((bundle / "audit.json").read_text())
    if report != {k: v for k, v in saved_report.items() if k != "feature_sets"}:
        raise RedshiftLabError("Quality/EDA count reproduction mismatch")
    ledger = pq.read_table(bundle / "identity_quality.parquet")
    for name, values in flags.items():
        if not np.array_equal(values, ledger[name].to_numpy()):
            raise RedshiftLabError("Quality ledger mismatch")
    reference = flags["reference_selected"]
    ids = [r["target_id"] for r, keep in zip(rows, reference, strict=True) if keep]
    if pq.read_table(bundle / "reference_ids.parquet")["target_id"].to_pylist() != ids:
        raise RedshiftLabError("Feature row/identity alignment mismatch")
    selected = {k: v[reference] for k, v in measurements.items()}
    for feature_set in ("F0", "F1", "F2"):
        pre = PhotometryPreprocessor.load(bundle / f"preprocess_{feature_set}.json")
        fresh = PhotometryPreprocessor(feature_set).fit(
            selected, fit_ids=ids, role="pilot_development"
        )
        if pre.state != fresh.state:
            raise RedshiftLabError("Preprocessor refit reproduction mismatch")
        features = pq.read_table(bundle / f"features_{feature_set}.parquet")
        matrix = pre.transform(selected, role="pilot_development")
        if features.column_names != pre.state["feature_names"] or not np.array_equal(
            matrix, np.column_stack([features[n].to_numpy() for n in features.column_names])
        ):
            raise RedshiftLabError("Feature reproduction mismatch")
    return {
        "status": "verified",
        "kind": "physics_pilot",
        "row_count": len(rows),
        "reference_rows": len(ids),
        "scope": "Offline raw/query/join/physics/QA/feature reproduction",
    }
