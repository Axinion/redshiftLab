"""Frozen split/selection outputs with closed test/adaptation label interfaces."""

import hashlib
import json
import re
import shutil
import time
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from astropy import units as u
from astropy_healpix import HEALPix

from redshiftlab.config import PHOTOMETRIC_FEATURES
from redshiftlab.data.frame import load_frame
from redshiftlab.data.quality import RELEASE_PHOTSYS, quality_audit
from redshiftlab.errors import PhaseBoundaryError, RedshiftLabError
from redshiftlab.features.physics import physical_photometry
from redshiftlab.pipeline import _photometry
from redshiftlab.provenance import digest, json_bytes, read_bounded, runtime_context, verify_bundle
from redshiftlab.splits.design import (
    CONDITIONS,
    FRACTIONS,
    ROLES,
    assign_groups,
    fit_selection_design,
    magnitude_groups,
    make_selection,
    overlap_summary,
)


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def load_split_config(path):
    c = json.loads(read_bounded(path, 65536))
    expected = {
        "split_version",
        "run_id",
        "seed",
        "nside",
        "order",
        "roles",
        "fractions",
        "selection_seeds",
        "min_calibration_group",
        "primary_feature_set",
        "selection_variable",
        "moderate_floor",
        "moderate_slope",
        "severe_floor",
        "severe_slope",
        "support_gap_quantile",
        "natural_shift",
        "source_support",
        "pilot_exposure_manifest_sha256",
    }
    if not isinstance(c, dict) or set(c) != expected:
        raise RedshiftLabError("Unexpected split config")
    if (
        c["split_version"] != 1
        or type(c["seed"]) is not int
        or not 0 <= c["seed"] < 2**32
        or c["nside"] != 8
        or c["order"] != "nested"
        or c["roles"] != list(ROLES)
        or c["fractions"] != list(FRACTIONS)
        or c["selection_seeds"] != [17, 43, 101]
        or c["min_calibration_group"] != 200
        or c["primary_feature_set"] != "F1"
        or (
            c["moderate_floor"],
            c["moderate_slope"],
            c["severe_floor"],
            c["severe_slope"],
            c["support_gap_quantile"],
        )
        != (0.25, 2.0, 0.05, 4.0, 0.75)
        or c["natural_shift"] != "south_source_to_north_target"
        or c["source_support"] != [0.001, 1.5]
        or c["selection_variable"] != "extinction_corrected_r_AB_magnitude"
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", c["run_id"])
    ):
        raise RedshiftLabError("Split/selection config differs from the frozen protocol")
    return c


def _write_json(path, value):
    with path.open("xb") as f:
        f.write(json_bytes(value))


def _write_table(path, columns):
    path.parent.mkdir(parents=True, exist_ok=True)
    table = columns if isinstance(columns, pa.Table) else pa.table(columns)
    pq.write_table(table, path, compression="zstd")


def pilot_exclusions(pilot):
    m = json.loads(read_bounded(pilot / "manifest.json", 65536))
    if m.get("kind") != "physics_pilot" or m.get("status") != "success":
        raise RedshiftLabError("Verified pilot required")
    for name, entry in m["files"].items():
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or file_hash(pilot / name) != entry["sha256"]:
            raise RedshiftLabError("Pilot artifact integrity mismatch")
    ex = json.loads((pilot / "development_exposure.json").read_text())
    deny = pq.read_table(pilot / "exposed_identity_keys.parquet").to_pylist()
    target = {r["target_id"] for r in deny} | set(ex["earlier_probe_target_ids"])
    imaging = {r["ls_id"] for r in deny if r["ls_id"] is not None and r["ls_id"] > 0}
    imaging.update(x for x in ex["earlier_probe_imaging_ids"] if x > 0)
    brick = {
        (r["release"], r["brickid"], r["brick_objid"])
        for r in deny
        if all(r[k] is not None for k in ("release", "brickid", "brick_objid")) and r["release"] > 0
    }
    return ex, target, imaging, brick


def partition_rows(rows, pilot, c):
    ex, blocked_targets, blocked_imaging, blocked_bricks = pilot_exclusions(pilot)
    phot = _photometry(rows)
    # Fixed physical computation has no learned state or label dependency.
    physical = physical_photometry(phot)
    coords = np.asarray([(r["ra_deg"], r["dec_deg"]) for r in rows], dtype=float)
    validpos = (
        np.all(np.isfinite(coords), axis=1)
        & (coords[:, 0] >= 0)
        & (coords[:, 0] < 360)
        & (coords[:, 1] >= -90)
        & (coords[:, 1] <= 90)
    )
    sky = np.full(len(rows), -1, dtype=np.int64)
    hp = HEALPix(nside=8, order="nested", frame="icrs")
    sky[validpos] = hp.lonlat_to_healpix(coords[validpos, 0] * u.deg, coords[validpos, 1] * u.deg)
    # Exact metadata-only exclusions/deduplication precede spatial allocation.
    from collections import Counter

    ls = Counter(r["ls_id"] for r in rows if r["ls_id"] is not None and r["ls_id"] > 0)
    keys = Counter(
        (r["release"], r["brickid"], r["brick_objid"])
        for r in rows
        if all(r[k] is not None for k in ("release", "brickid", "brick_objid")) and r["release"] > 0
    )
    candidate = np.zeros(len(rows), dtype=bool)
    pilot_overlap = np.zeros(len(rows), dtype=bool)
    for i, r in enumerate(rows):
        key = (r["release"], r["brickid"], r["brick_objid"])
        pilot_overlap[i] = (
            r["target_id"] in blocked_targets
            or r["ls_id"] in blocked_imaging
            or key in blocked_bricks
            or int(sky[i]) in ex["excluded_from_future_final_test_pixels"]
        )
        candidate[i] = (
            validpos[i]
            and not pilot_overlap[i]
            and r["ls_id"] is not None
            and r["ls_id"] > 0
            and r["release"] in RELEASE_PHOTSYS
            and r["brickid"] is not None
            and r["brickid"] > 0
            and r["brick_objid"] is not None
            and r["brick_objid"] >= 0
            and ls[r["ls_id"]] == 1
            and keys[key] == 1
        )
    if not np.any(candidate):
        raise RedshiftLabError("No identity-clean unexposed spatial candidates")
    allocation = assign_groups(sky[candidate], seed=c["seed"])
    raw_role = np.array(
        [
            allocation.get(int(g), "excluded") if keep else "excluded"
            for g, keep in zip(sky, candidate, strict=True)
        ]
    )
    # Only after the map is frozen, run predeclared automated spectroscopic QA.
    flags, _ = quality_audit(
        rows, physical, z_min=c["source_support"][0], z_max=c["source_support"][1]
    )
    eligible = candidate & flags["reference_selected"]
    role = np.where(eligible, raw_role, "excluded")
    design = fit_selection_design(
        [r["target_id"] for r, k in zip(rows, role == "train", strict=True) if k],
        physical["mag_r"][role == "train"],
        role="train",
        seed=c["seed"],
    )
    report = {
        "raw_source_rows": len(rows),
        "identity_clean_spatial_candidates": int(candidate.sum()),
        "eligible_reference_rows": int(eligible.sum()),
        "pilot_overlap_rows_excluded": int(pilot_overlap.sum()),
        "role_counts": {r: int((role == r).sum()) for r in ROLES},
        "role_occupied_groups": {r: len(set(sky[role == r].tolist())) for r in ROLES},
        "fractions_target": dict(zip(ROLES, FRACTIONS, strict=True)),
        "role_assignment_inputs": "Exact identities, positions and pre-quality group counts only",
        "quality_policy": "Unchanged Phase02 BGS/LRG reference; automated eligibility only",
        "final_test_label_EDA": False,
        "adaptation_labels_available": False,
        "pilot_cells_excluded": ex["excluded_from_future_final_test_pixels"],
        "sampling_probabilities": (
            "Unknown acquisition probabilities; "
            "artificial selection probabilities recorded separately"
        ),
    }
    if any(report["role_occupied_groups"][r] < 2 or report["role_counts"][r] == 0 for r in ROLES):
        raise RedshiftLabError(
            "Post-quality role/block counts inadequate; no outcome-driven repartition"
        )
    return phot, physical, flags, sky, candidate, raw_role, role, design, report


def create_benchmark(frame, config_path, pilot, root, *, execute=False):
    c = load_split_config(config_path)
    if digest((pilot / "manifest.json").read_bytes()) != c["pilot_exposure_manifest_sha256"]:
        raise RedshiftLabError("Split exposure manifest mismatch")
    if not execute:
        return {
            "status": "dry_run",
            "scope": "Whole-group splits and source-selection only",
            "config": c,
        }
    started = time.monotonic()
    rows, index = load_frame(frame, root)
    if not index["complete_cap"]:
        raise RedshiftLabError("Incomplete fresh frame; final split gate cannot pass")
    phot, physical, flags, sky, candidate, raw_role, role, design, report = partition_rows(
        rows, pilot, c
    )
    output = root / "data/benchmarks" / c["run_id"]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir()
    try:
        ids = np.asarray([r["target_id"] for r in rows], dtype=np.int64)
        _write_table(
            output / "identities.parquet",
            {
                "target_id": pa.array(ids, type=pa.int64()),
                "ls_id": pa.array([r["ls_id"] for r in rows], type=pa.int64()),
                "release": pa.array([r["release"] for r in rows], type=pa.int64()),
                "brickid": pa.array([r["brickid"] for r in rows], type=pa.int64()),
                "brick_objid": pa.array([r["brick_objid"] for r in rows], type=pa.int64()),
                "sky_group": sky,
                "candidate": candidate,
                "allocated_role": raw_role,
                "role": role,
            },
        )
        groups = sorted(set(sky[candidate].tolist()))
        _write_table(
            output / "groups.parquet",
            {
                "sky_group": groups,
                "role": [raw_role[np.flatnonzero(candidate & (sky == g))[0]] for g in groups],
                "pre_quality_rows": [int(np.sum(candidate & (sky == g))) for g in groups],
                "eligible_rows": [int(np.sum((role != "excluded") & (sky == g))) for g in groups],
            },
        )
        photsys = np.array([RELEASE_PHOTSYS.get(r["release"], "unknown") for r in rows])
        for r in ROLES:
            keep = role == r
            order = np.argsort(ids[keep])
            rid = ids[keep][order]
            _write_table(
                output / f"covariates/{r}.parquet",
                {
                    "target_id": pa.array(rid, type=pa.int64()),
                    **{k: phot[k][keep][order] for k in PHOTOMETRIC_FEATURES},
                },
            )
            _write_table(
                output / f"design/{r}.parquet",
                {
                    "target_id": pa.array(rid, type=pa.int64()),
                    "r_mag": physical["mag_r"][keep][order],
                    "photsys": photsys[keep][order],
                    "missing_wise": (~physical["valid_w1"] | ~physical["valid_w2"])[keep][order],
                    "magnitude_group": magnitude_groups(physical["mag_r"][keep][order], design),
                },
            )
            positions = np.flatnonzero(keep)[order]
            _write_table(
                output / f"private/labels_{r}.parquet",
                {
                    "target_id": pa.array(rid, type=pa.int64()),
                    "z_spec": np.array([rows[i]["z_spec"] for i in positions], dtype=float),
                    "zerr": pa.array([rows[i]["zerr"] for i in positions], type=pa.float64()),
                    "is_bgs": flags["is_bgs"][positions],
                    "is_lrg": flags["is_lrg"][positions],
                    "is_elg": flags["is_elg"][positions],
                },
            )
            (output / f"private/labels_{r}.parquet").chmod(0o600)
        _write_json(output / "config.json", c)
        _write_json(output / "selection_design.json", design)
        _write_json(
            output / "pilot_exposure.json",
            json.loads((pilot / "development_exposure.json").read_text()),
        )
        summaries = []
        overlap = []
        adapt = physical["mag_r"][role == "adaptation"]
        for seed in c["selection_seeds"]:
            for condition in CONDITIONS:
                for r in ("train", "calibration"):
                    keep = role == r
                    table, summary = make_selection(
                        ids[keep], physical["mag_r"][keep], design, condition, seed, role=r
                    )
                    _write_table(output / f"selections/{r}_{condition}_{seed}.parquet", table)
                    summaries.append(summary)
                    if r == "train":
                        order = np.argsort(ids[keep])
                        ov = overlap_summary(
                            physical["mag_r"][keep][order], table["selected"], adapt, design
                        )
                        ov.update(seed=seed, condition=condition)
                        overlap.append(ov)
        _write_json(output / "selection_summary.json", summaries)
        _write_json(output / "overlap.json", overlap)
        natural = {
            r: {
                "source_south_ids": sorted(ids[(role == r) & (photsys == "S")].tolist())
                if r in {"train", "calibration"}
                else [],
                "target_north_ids": sorted(ids[(role == r) & (photsys == "N")].tolist())
                if r in {"validation", "test", "adaptation"}
                else [],
            }
            for r in ROLES
        }
        _write_json(output / "natural_shift_ids.json", natural)
        _write_json(
            output / "cohorts.json",
            {
                "primary": ["r_bright", "r_faint", "invalid_r"],
                "secondary": [
                    "missing_WISE",
                    "PHOTSYS_N",
                    "PHOTSYS_S",
                    "BGS",
                    "LRG",
                    "ELG_overlaps",
                ],
                "threshold_source": "Unselected train covariates only",
                "target_bits": "Private diagnostic only; never feature/calibration group",
                "natural_direction": (
                    "South source/calibration to North target/adaptation; "
                    "fixed North test IDs across methods"
                ),
                "calibration_minimum": 200,
                "fallback": (
                    "Global fallback for a group with fewer than 200 selected calibration rows; "
                    "report counts and fallback"
                ),
            },
        )
        _write_json(
            output / "access_policy.json",
            {
                "version": 1,
                "test_labels": "Closed until separately authorized Phase08",
                "test_covariates": "Closed to default design/fitting loaders; IDs/groups allowed",
                "adaptation_labels": "Never available to fitting interface",
                "calibration_labels": "Closed until authorized calibration phase",
                "raw_labels": "Automated eligibility/archive only; no outcome EDA",
                "security_scope": "Workflow guard; no adversarial filesystem isolation",
            },
        )
        report["natural_shift_counts"] = {
            r: {k: len(v) for k, v in obj.items()} for r, obj in natural.items()
        }
        report["fixed_reference_ids_sha256"] = {
            r: digest(json_bytes(sorted(ids[role == r].tolist())))
            for r in ("validation", "test", "adaptation")
        }
        _write_json(output / "report.json", report)
        _plot(output)
        _write_json(
            output / "resources.json",
            {
                "elapsed_seconds": time.monotonic() - started,
                "workers": 1,
                "runtime": runtime_context(root),
                "free_disk_bytes": shutil.disk_usage(root).free,
            },
        )
        files = {
            str(p.relative_to(output)): {"bytes": p.stat().st_size, "sha256": file_hash(p)}
            for p in sorted(output.rglob("*"))
            if p.is_file()
        }
        _write_json(
            output / "manifest.json",
            {
                "manifest_version": 3,
                "kind": "spatial_selection_benchmark",
                "status": "success",
                "run_id": c["run_id"],
                "files": files,
                "source_frame": "../../raw/" + frame.name,
                "source_frame_manifest_sha256": file_hash(frame / "manifest.json"),
                "pilot_bundle": "../../processed/" + pilot.name,
                "pilot_manifest_sha256": file_hash(pilot / "manifest.json"),
                "source_rows": len(rows),
                "reference_rows": int((role != "excluded").sum()),
                "final_test_state": "closed",
                "runtime": runtime_context(root),
            },
        )
    except BaseException:
        shutil.rmtree(output)
        raise
    return {
        "status": "success",
        "bundle": str(output),
        "source_rows": len(rows),
        "reference_rows": report["eligible_reference_rows"],
        "role_counts": report["role_counts"],
        "final_test_state": "closed",
        "scope": "No model fitting or final-test outcome inspection",
    }


def _plot(output):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    train = pq.read_table(output / "design/train.parquet")["r_mag"].to_numpy()
    adapt = pq.read_table(output / "design/adaptation.parquet")["r_mag"].to_numpy()
    groups = pq.read_table(output / "groups.parquet").to_pydict()
    hp = HEALPix(nside=8, order="nested")
    lon, lat = hp.healpix_to_lonlat(np.array(groups["sky_group"]))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    edges = np.linspace(np.nanmin(train), np.nanmax(train), 30)
    axes[0].hist(train[np.isfinite(train)], bins=edges, histtype="step", label="Training parent")
    axes[0].hist(
        adapt[np.isfinite(adapt)], bins=edges, histtype="step", label="Adaptation covariates"
    )
    axes[0].set(xlabel="Corrected r (AB magnitude)", ylabel="Count")
    axes[0].legend()
    for r in ROLES:
        keep = np.array(groups["role"]) == r
        axes[1].scatter(lon.to_value(u.deg)[keep], lat.to_value(u.deg)[keep], s=15, label=r)
    axes[1].set(xlabel="NSIDE8 group center RA (deg)", ylabel="Dec (deg)")
    axes[1].legend(fontsize=7)
    fig.suptitle("Phase03 design diagnostics — no test outcomes")
    fig.savefig(
        output / "design_diagnostics.png", dpi=140, metadata={"Software": "RedshiftLab Phase03"}
    )
    plt.close(fig)


def verify_benchmark(bundle):
    m = json.loads(read_bounded(bundle / "manifest.json", 65536))
    if (m.get("manifest_version"), m.get("kind"), m.get("status")) != (
        3,
        "spatial_selection_benchmark",
        "success",
    ):
        raise RedshiftLabError("Not a frozen spatial selection benchmark")
    if not 1 <= len(m["files"]) <= 100:
        raise RedshiftLabError("Unexpected benchmark inventory")
    for name, entry in m["files"].items():
        p = bundle / name
        if (
            ".." in Path(name).parts
            or p.resolve().is_relative_to(bundle.resolve()) is False
            or not re.fullmatch(r"[A-Za-z0-9_./-]+", name)
            or p.stat().st_size != entry["bytes"]
            or file_hash(p) != entry["sha256"]
        ):
            raise RedshiftLabError("Benchmark artifact integrity mismatch")
    source = (bundle / m["source_frame"]).resolve()
    pilot = (bundle / m["pilot_bundle"]).resolve()
    if (
        file_hash(source / "manifest.json") != m["source_frame_manifest_sha256"]
        or file_hash(pilot / "manifest.json") != m["pilot_manifest_sha256"]
    ):
        raise RedshiftLabError("Benchmark source/exposure provenance mismatch")
    sm = verify_bundle(source)
    if sm.get("transport") == "official_fits":
        from redshiftlab.data.fits_frame import verify_official_lineage

        # Hash-only physical lineage verification keeps all outcome values closed.
        verify_official_lineage(source, source.parents[2])
    for name in ("batches.json", "failures.json"):
        for r in json.loads((source / name).read_text()):
            if not re.fullmatch(r"[A-Za-z0-9_-]+", r["bundle"]):
                raise RedshiftLabError("Unsafe frame source path")
            p = source.parent / r["bundle"]
            if file_hash(p / "manifest.json") != r["manifest_sha256"]:
                raise RedshiftLabError("Source batch hash mismatch")
            verify_bundle(p)  # Hash raw bytes; never parse final-test redshift values here.
    if sm.get("kind") != "frame_index":
        raise RedshiftLabError("Benchmark source is not a fresh frame")
    c = load_split_config(bundle / "config.json")
    ledger = pq.read_table(bundle / "identities.parquet").to_pydict()
    ids = np.asarray(ledger["target_id"], dtype=np.int64)
    sky = np.array(ledger["sky_group"])
    candidate = np.array(ledger["candidate"])
    roles = np.array(ledger["role"])
    allocated = np.array(ledger["allocated_role"])
    allocation = assign_groups(sky[candidate], seed=c["seed"])
    if not all(allocated[i] == allocation[int(sky[i])] for i in np.flatnonzero(candidate)):
        raise RedshiftLabError("Seeded group allocation reproduction mismatch")
    ex, target, imaging, brick = pilot_exclusions(pilot)
    used = np.flatnonzero(roles != "excluded")
    if len(set(ids[used].tolist())) != len(used):
        raise RedshiftLabError("Repeated eligible identity")
    seen_ls = set()
    seen_brick = set()
    seen_groups = {}
    for i in used:
        key = (ledger["release"][i], ledger["brickid"][i], ledger["brick_objid"][i])
        ls = ledger["ls_id"][i]
        g = int(sky[i])
        if (
            ids[i] in target
            or ls in imaging
            or key in brick
            or g in ex["excluded_from_future_final_test_pixels"]
            or ls in seen_ls
            or key in seen_brick
            or (g in seen_groups and seen_groups[g] != roles[i])
        ):
            raise RedshiftLabError("Pilot/shared identity/group leakage")
        seen_ls.add(ls)
        seen_brick.add(key)
        seen_groups[g] = roles[i]
    report = json.loads((bundle / "report.json").read_text())
    if (
        len(ids) != m["source_rows"]
        or len(ids) != sm["source_rows"]
        or len(used) != m["reference_rows"]
        or len(used) != report["eligible_reference_rows"]
        or report["role_counts"] != {r: int(np.sum(roles == r)) for r in ROLES}
        or not set(roles.tolist()) <= set(ROLES) | {"excluded"}
        or np.any((roles != "excluded") & (roles != allocated))
        or np.any((roles != "excluded") & ~candidate)
    ):
        raise RedshiftLabError("Benchmark role/count report mismatch")
    for r in ROLES:
        if len(set(sky[roles == r].tolist())) < 2:
            raise RedshiftLabError("Inadequate eligible spatial blocks")
    for r, expected_hash in report["fixed_reference_ids_sha256"].items():
        if expected_hash != digest(json_bytes(sorted(ids[roles == r].tolist()))):
            raise RedshiftLabError("Fixed reference identities changed across conditions")
    train = pq.read_table(bundle / "design/train.parquet")
    state = fit_selection_design(
        train["target_id"].to_pylist(), train["r_mag"].to_numpy(), role="train", seed=c["seed"]
    )
    if state != json.loads((bundle / "selection_design.json").read_text()):
        raise RedshiftLabError("Training-only design reproduction mismatch")
    expected_summaries = []
    overlap = []
    adapt = pq.read_table(bundle / "design/adaptation.parquet")["r_mag"].to_numpy()
    for seed in c["selection_seeds"]:
        for condition in CONDITIONS:
            for role in ("train", "calibration"):
                t = pq.read_table(bundle / f"design/{role}.parquet")
                data, summary = make_selection(
                    t["target_id"].to_pylist(),
                    t["r_mag"].to_numpy(),
                    state,
                    condition,
                    seed,
                    role=role,
                )
                saved = pq.read_table(bundle / f"selections/{role}_{condition}_{seed}.parquet")
                if not pa.table(data).equals(saved):
                    raise RedshiftLabError("Selection seed/ID/probability reproduction mismatch")
                expected_summaries.append(summary)
                if role == "train":
                    ov = overlap_summary(t["r_mag"].to_numpy(), data["selected"], adapt, state)
                    ov.update(seed=seed, condition=condition)
                    overlap.append(ov)
    if expected_summaries != json.loads(
        (bundle / "selection_summary.json").read_text()
    ) or overlap != json.loads((bundle / "overlap.json").read_text()):
        raise RedshiftLabError("Selection/overlap summary mismatch")
    for role in ROLES:
        expected = sorted(ids[roles == role].tolist())
        for name in (
            f"covariates/{role}.parquet",
            f"design/{role}.parquet",
            f"private/labels_{role}.parquet",
        ):
            # Read identity column only from private artifacts; no label value access.
            if (
                pq.read_table(bundle / name, columns=["target_id"])["target_id"].to_pylist()
                != expected
            ):
                raise RedshiftLabError("Role identity alignment mismatch")
        if set(pq.read_schema(bundle / f"covariates/{role}.parquet").names) != set(
            PHOTOMETRIC_FEATURES
        ) | {"target_id"}:
            raise RedshiftLabError("Forbidden predictor input")
    return {
        "status": "verified",
        "kind": "spatial_selection_benchmark",
        "reference_rows": len(used),
        "role_counts": {r: int(np.sum(roles == r)) for r in ROLES},
        "final_test_state": "closed",
        "scope": "Identity/group/design/selection reproduction; no test label values parsed",
    }


def load_covariates(bundle, role):
    if role not in ROLES:
        raise RedshiftLabError("Unknown role")
    if role == "test":
        raise PhaseBoundaryError("Final-test covariates are closed to design/fitting loaders")
    verify_benchmark(bundle)
    return pq.read_table(bundle / f"covariates/{role}.parquet")


def load_labels(bundle, role):
    if role not in {"train", "validation"}:
        raise PhaseBoundaryError(
            "Only train/validation labels are available; calibration/test/adaptation closed"
        )
    verify_benchmark(bundle)
    return pq.read_table(bundle / f"private/labels_{role}.parquet", columns=["target_id", "z_spec"])
