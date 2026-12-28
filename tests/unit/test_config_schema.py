import csv
import io

import pytest
import yaml

from redshiftlab.config import load_config
from redshiftlab.data.schema import parse_int64, validate_csv
from redshiftlab.errors import RedshiftLabError


def edit_row(payload, **changes):
    reader = csv.DictReader(io.StringIO(payload.decode()))
    rows = list(reader)
    rows[0].update(changes)
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=reader.fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


@pytest.mark.parametrize("value", ["1.0", "9e15", "NaN", "9223372036854775808"])
def test_identifiers_never_float(value):
    with pytest.raises(RedshiftLabError):
        parse_int64(value, "target_id", identifier=True)


def test_large_identifier_exact():
    assert parse_int64("9007199254740993", "target_id", identifier=True) == 9007199254740993


def test_signed_flux_and_invalid_ivar_are_retained(cfg, payload):
    report = validate_csv(payload, cfg)
    assert report["row_count"] == 2
    assert report["rows_dropped"] == 0
    assert report["negative_flux_counts"]["g"] == 1
    assert report["invalid_measurement_counts"]["w1"] == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"ra_deg": "360"},
        {"dec_deg": "nan"},
        {"target_id": "9007199254740993.0"},
        {"z_spec": "2.0"},
        {"survey": "sv3"},
        {"zcat_primary": "f"},
        {"zwarn": "1"},
        {"spectype": "STAR"},
    ],
)
def test_invalid_identity_position_or_filter_rejected(cfg, payload, changes):
    with pytest.raises(RedshiftLabError):
        validate_csv(edit_row(payload, **changes), cfg)


def test_duplicate_imaging_or_target_rejected(cfg, payload):
    for field in ("target_id", "ls_id"):
        reader = csv.DictReader(io.StringIO(payload.decode()))
        rows = list(reader)
        rows[1][field] = rows[0][field]
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        with pytest.raises(RedshiftLabError, match="Duplicate"):
            validate_csv(stream.getvalue().encode(), cfg)


def test_more_than_probe_cap_rejected(cfg, payload):
    lines = payload.splitlines(keepends=True)
    with pytest.raises(RedshiftLabError, match="row cap"):
        validate_csv(lines[0] + lines[1] * 101, cfg)


@pytest.mark.parametrize(
    "patch",
    [
        {"feature_allowlist": ["flux_g", "z_spec"]},
        {"feature_allowlist": ["desi_target"]},
        {"sample_cap": 101},
        {"sample_cap": True},
        {"spectroscopy_release": "DESI_DR2"},
        {"endpoint": "https://example.invalid/tap/sync"},
        {"resources": {"working_disk_gb": 10}},
        {"unexpected": "typo"},
        {"profile": []},
    ],
)
def test_config_policy_and_unknown_keys(tmp_path, cfg, patch):
    value = cfg.snapshot()
    value["feature_allowlist"] = list(value["feature_allowlist"])
    value.update(patch)
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(value))
    with pytest.raises(RedshiftLabError):
        load_config(path)


def test_missing_column_and_duplicate_header(cfg, payload):
    with pytest.raises(RedshiftLabError):
        validate_csv(payload.replace(b"flux_g,", b"unknown_column,", 1), cfg)
    with pytest.raises(RedshiftLabError, match="unique"):
        validate_csv(b"target_id,target_id\n1,2\n", cfg)
