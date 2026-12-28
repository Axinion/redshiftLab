import numpy as np

from redshiftlab.data.quality import quality_audit
from redshiftlab.data.schema import BANDS
from redshiftlab.features.physics import physical_photometry


def row(i=1, **overrides):
    values = dict(
        target_id=9007199254740993 + i,
        ls_id=9007199254741000 + i,
        matched_photometry_id=9007199254740993 + i,
        release=9010,
        brickid=100,
        brick_objid=i,
        ra_deg=120.0,
        dec_deg=20.0,
        survey="main",
        spectype="GALAXY",
        zcat_primary=True,
        zwarn=0,
        coadd_fiberstatus=0,
        z_spec=0.3,
        deltachi2=41.0,
        bgs_target=1,
        desi_target=1 << 60,
        program="bright",
        maskbits=0,
        nobs_g=1,
        nobs_r=1,
        nobs_z=1,
        wisemask_w1=0,
        wisemask_w2=0,
    )
    values.update(
        {
            f"{p}_{b}": {"flux": -1.0, "ivar": 1.0, "mw_transmission": 0.8}[p]
            for b in BANDS
            for p in ("flux", "ivar", "mw_transmission")
        }
    )
    values.update(overrides)
    return values


def audit(rows):
    measurements = {
        f"{p}_{b}": np.asarray([r[f"{p}_{b}"] for r in rows])
        for b in BANDS
        for p in ("flux", "ivar", "mw_transmission")
    }
    return quality_audit(rows, physical_photometry(measurements))


def test_published_class_cut_boundaries_and_elg_unknown():
    rows = [
        row(1),
        row(2, deltachi2=40),
        row(3, bgs_target=0, desi_target=1, deltachi2=16),
        row(4, bgs_target=0, desi_target=1, deltachi2=15),
        row(5, bgs_target=0, desi_target=2, deltachi2=1000),
    ]
    flags, report = audit(rows)
    assert flags["reference_selected"].tolist() == [True, False, True, False, False]
    assert flags["baseline_selected"].all()  # Negative flux does not reject a row.
    assert report["membership_counts"]["elg_only_quality_unavailable"] == 1
    assert report["reference_rows"] == 2


def test_duplicate_imaging_keys_quarantine_every_member():
    rows = [row(1), row(2, ls_id=row(1)["ls_id"]), row(3, brick_objid=1), row(4)]
    flags, report = audit(rows)
    assert flags["reject_ambiguous_imaging_identity"].tolist() == [True, True, True, False]
    assert report["ambiguous_rows_quarantined"] == 3
    assert report["duplicate_ls_id_groups"] == 1
    assert report["duplicate_brick_key_groups"] == 1
    assert report["reference_rows"] == 1


def test_mask_coverage_release_and_redshift_sensitivity():
    rows = [
        row(1, maskbits=1 << 2),
        row(2, maskbits=1 << 10),
        row(3, release=9000),
        row(4, nobs_g=0),
        row(5, z_spec=0.001),
        row(6, z_spec=1.5),
        row(7, release=9011),
    ]
    flags, report = audit(rows)
    assert flags["reference_selected"].tolist() == [True, False, False, False, False, True, True]
    assert report["strict_reference_rows"] == 2
    assert report["photometric_system_counts"] == {"S": 5, "N": 1, "unknown": 1}


def test_masked_or_missing_wise_retains_row_and_nonfinite_audit_is_json_safe():
    from redshiftlab.pipeline import _photometry, _summarize
    from redshiftlab.provenance import json_bytes

    rows = [row(1, maskbits=1 << 8, wisemask_w1=4, ivar_w2=0)]
    physical = physical_photometry(_photometry(rows))
    flags, report = quality_audit(rows, physical)
    assert flags["reference_selected"].tolist() == [True]
    assert not physical["valid_w1"][0] and not physical["valid_w2"][0]
    json_bytes(_summarize(rows, physical, flags, report))
    rows[0]["flux_g"] = np.inf
    physical = physical_photometry(_photometry(rows))
    flags, report = quality_audit(rows, physical)
    assert not flags["reference_selected"].any()
    json_bytes(_summarize(rows, physical, flags, report))
