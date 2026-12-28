"""Explicit DR1 reference-quality and DR9 imaging decisions; every row is retained in audit."""

from collections import Counter

import numpy as np

from redshiftlab.errors import RedshiftLabError

RELEASE_PHOTSYS = {9010: "S", 9011: "N", 9012: "S"}
PERMISSIVE_BITS = (1, 10, 12, 13)
STRICT_BITS = (0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13)
PERMISSIVE_MASK = sum(1 << i for i in PERMISSIVE_BITS)
STRICT_MASK = sum(1 << i for i in STRICT_BITS)


def quality_audit(rows: list[dict], physical: dict, *, z_min=0.001, z_max=1.5) -> tuple[dict, dict]:
    n = len(rows)
    if n == 0 or len({r["target_id"] for r in rows}) != n:
        raise RedshiftLabError("Quality audit requires nonempty, unique target IDs")

    def flag(fn):
        return np.asarray([bool(fn(r)) for r in rows], dtype=bool)

    def finite(v):
        return v is not None and np.isfinite(v)

    ls_counts = Counter(r["ls_id"] for r in rows if r["ls_id"] is not None)
    brick_counts = Counter(
        (r["release"], r["brickid"], r["brick_objid"])
        for r in rows
        if all(r.get(k) is not None for k in ("release", "brickid", "brick_objid"))
    )
    duplicate = flag(
        lambda r: (
            (r["ls_id"] is not None and ls_counts[r["ls_id"]] > 1)
            or brick_counts.get((r.get("release"), r.get("brickid"), r.get("brick_objid")), 0) > 1
        )
    )
    bgs = flag(lambda r: r.get("bgs_target") is not None and (r["bgs_target"] & 3) != 0)
    lrg = flag(lambda r: r.get("desi_target") is not None and (r["desi_target"] & 1) != 0)
    elg = flag(lambda r: r.get("desi_target") is not None and (r["desi_target"] & 2) != 0)
    delta15 = flag(lambda r: finite(r["deltachi2"]) and r["deltachi2"] > 15)
    delta40 = flag(lambda r: finite(r["deltachi2"]) and r["deltachi2"] > 40)
    reasons = {
        "unmatched_photometry": flag(lambda r: r["matched_photometry_id"] is None),
        "invalid_imaging_identity": flag(
            lambda r: (
                r["ls_id"] is None
                or r["ls_id"] <= 0
                or any(r.get(k) is None or r[k] < 0 for k in ("brickid", "brick_objid"))
            )
        ),
        "ambiguous_imaging_identity": duplicate,
        "unknown_dr9_release": flag(lambda r: r["release"] not in RELEASE_PHOTSYS),
        "invalid_coordinates": flag(
            lambda r: (
                not (
                    finite(r["ra_deg"])
                    and finite(r["dec_deg"])
                    and 0 <= r["ra_deg"] < 360
                    and -90 <= r["dec_deg"] <= 90
                )
            )
        ),
        "bad_source_flags": flag(
            lambda r: (
                (r["survey"], r["spectype"], r["zcat_primary"], r["zwarn"], r["coadd_fiberstatus"])
                != ("main", "GALAXY", True, 0, 0)
            )
        ),
        "outside_redshift_support": flag(
            lambda r: not finite(r["z_spec"]) or not z_min < r["z_spec"] <= z_max
        ),
        "missing_optical_observations": flag(
            lambda r: any(
                r.get(f"nobs_{b}") is None or r[f"nobs_{b}"] <= 0 for b in ("g", "r", "z")
            )
        ),
        "invalid_optical_measurement": ~np.logical_and.reduce(
            [physical[f"valid_{b}"] for b in ("g", "r", "z")]
        ),
        "permissive_mask_rejected": flag(
            lambda r: r["maskbits"] is None or (r["maskbits"] & PERMISSIVE_MASK) != 0
        ),
    }
    baseline = ~np.logical_or.reduce(list(reasons.values()))
    class_quality = (bgs & delta40) | (lrg & delta15)
    strict_mask = flag(lambda r: r["maskbits"] is not None and (r["maskbits"] & STRICT_MASK) == 0)
    reference = baseline & class_quality
    flags = {
        **{f"reject_{k}": v for k, v in reasons.items()},
        "is_bgs": bgs,
        "is_lrg": lrg,
        "is_elg": elg,
        "class_quality_available": bgs | lrg,
        "class_quality_pass": class_quality,
        "elg_quality_unavailable": elg & ~bgs & ~lrg,
        "baseline_selected": baseline,
        "reference_selected": reference,
        "strict_reference_selected": reference & strict_mask,
    }
    remaining = np.ones(n, dtype=bool)
    flow = [{"step": "raw_source_rows", "remaining": n, "removed_at_step": 0}]
    for name, rejected in reasons.items():
        removed = int(np.sum(remaining & rejected))
        remaining &= ~rejected
        flow.append({"step": name, "remaining": int(remaining.sum()), "removed_at_step": removed})
    flow.append(
        {
            "step": "published_bgs_lrg_quality",
            "remaining": int(reference.sum()),
            "removed_at_step": int((baseline & ~class_quality).sum()),
        }
    )
    report = {
        "raw_rows": n,
        "unique_targets": n,
        "matched_rows": int((~reasons["unmatched_photometry"]).sum()),
        "unmatched_rows": int(reasons["unmatched_photometry"].sum()),
        "duplicate_ls_id_groups": sum(v > 1 for v in ls_counts.values()),
        "duplicate_brick_key_groups": sum(v > 1 for v in brick_counts.values()),
        "ambiguous_rows_quarantined": int(duplicate.sum()),
        "baseline_rows": int(baseline.sum()),
        "reference_rows": int(reference.sum()),
        "strict_reference_rows": int((reference & strict_mask).sum()),
        "overlapping_rejection_counts": {k: int(v.sum()) for k, v in reasons.items()},
        "selection_flow": flow,
        "membership_counts": {
            "bgs": int(bgs.sum()),
            "lrg": int(lrg.sum()),
            "elg": int(elg.sum()),
            "bgs_lrg_overlap": int((bgs & lrg).sum()),
            "lrg_elg_overlap": int((lrg & elg).sum()),
            "elg_only_quality_unavailable": int((elg & ~bgs & ~lrg).sum()),
            "neither_bgs_nor_lrg": int((~bgs & ~lrg).sum()),
        },
        "quality_sensitivity_baseline_counts": {
            "deltachi2_gt9": int(
                (baseline & flag(lambda r: finite(r["deltachi2"]) and r["deltachi2"] > 9)).sum()
            ),
            "deltachi2_gt15": int((baseline & delta15).sum()),
            "deltachi2_gt40": int((baseline & delta40).sum()),
            "published_class_specific": int(reference.sum()),
        },
        "permissive_mask_bits": list(PERMISSIVE_BITS),
        "strict_mask_bits": list(STRICT_BITS),
        "photometric_system_counts": dict(
            Counter(RELEASE_PHOTSYS.get(r["release"], "unknown") for r in rows)
        ),
        "program_counts": dict(Counter(r["program"] for r in rows)),
        "quality_scope": "Pilot DR1 BGS bright/faint or LRG reference; ELG-only QA unavailable",
        "objtype_limitation": "OBJTYPE absent in Data Lab zpix; GALAXY/primary/quality proxy only",
        "duplicate_policy": "All ambiguous imaging keys quarantined; no arbitrary first match",
        "negative_flux_policy": "Retained when measurement valid; no positive-flux row cut",
        "inclusion_probabilities": "unknown; no survey prevalence or representativeness claim",
    }
    return flags, report
