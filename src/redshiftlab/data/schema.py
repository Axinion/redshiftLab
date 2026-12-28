"""Canonical probe fields and exact CSV validation, without physical preprocessing."""

import csv
import io
import math
import re
from dataclasses import asdict, dataclass

from redshiftlab.config import Config
from redshiftlab.errors import RedshiftLabError

BANDS = ("g", "r", "z", "w1", "w2")


@dataclass(frozen=True)
class Field:
    name: str
    table: str
    source: str
    dtype: str
    role: str
    unit: str | None = None
    required: bool = True
    nullable: bool = False


FIELDS = (
    Field("target_id", "zpix", "targetid", "int64", "identity"),
    Field("z_spec", "zpix", "z", "float64", "label"),
    Field("zwarn", "zpix", "zwarn", "int64", "quality"),
    Field("deltachi2", "zpix", "deltachi2", "float64", "quality", nullable=True),
    Field("spectype", "zpix", "spectype", "string", "quality"),
    Field("survey", "zpix", "survey", "string", "selection"),
    Field("program", "zpix", "program", "string", "selection"),
    Field("zcat_primary", "zpix", "zcat_primary", "boolean", "quality"),
    Field("main_primary", "zpix", "main_primary", "boolean", "quality", required=False),
    Field("desi_target", "zpix", "desi_target", "int64", "selection", required=False),
    Field("bgs_target", "zpix", "bgs_target", "int64", "selection", required=False),
    Field("release", "photometry", "release", "int64", "identity"),
    Field("ls_id", "photometry", "ls_id", "int64", "identity"),
    Field("ra_deg", "photometry", "ra", "float64", "position", "deg"),
    Field("dec_deg", "photometry", "dec", "float64", "position", "deg"),
    *(
        field
        for band in BANDS
        for field in (
            Field(
                f"flux_{band}",
                "photometry",
                f"flux_{band}",
                "float64",
                "photometry",
                "nanomaggy_AB",
                nullable=True,
            ),
            Field(
                f"ivar_{band}",
                "photometry",
                f"flux_ivar_{band}",
                "float64",
                "photometry",
                "nanomaggy^-2",
                nullable=True,
            ),
            Field(
                f"mw_transmission_{band}",
                "photometry",
                f"mw_transmission_{band}",
                "float64",
                "photometry",
                "dimensionless",
                nullable=True,
            ),
        )
    ),
    Field("maskbits", "photometry", "maskbits", "int64", "imaging", required=False),
    Field("morphology", "photometry", "morphtype", "string", "imaging", required=False),
    *(
        Field(f"nobs_{b}", "photometry", f"nobs_{b}", "int64", "imaging", required=False)
        for b in ("g", "r", "z")
    ),
    Field("photsys", "photometry", "photsys", "string", "diagnostic", required=False),
)
BY_NAME = {f.name: f for f in FIELDS}


def contract() -> dict:
    return {
        "schema_version": 1,
        "status": "canonical_contract_not_live_schema",
        "units_status": "documented_expected_units_not_inferred_from_values",
        "fields": [asdict(f) for f in FIELDS],
        "photsys_note": "Optional direct photometry field only; no target-table join is assumed",
    }


def parse_int64(value: str, name: str, *, identifier: bool = False) -> int:
    if not re.fullmatch(r"[+-]?[0-9]+", value):
        raise RedshiftLabError(f"{name}: expected exact integer text, never a floating-point ID")
    result = int(value)
    if not -(2**63) <= result < 2**63 or (identifier and result < 0):
        raise RedshiftLabError(f"{name}: outside canonical signed-int64 range")
    return result


def read_csv(payload: bytes, *, max_bytes: int, max_rows: int) -> tuple[list[str], list[dict]]:
    if len(payload) > max_bytes:
        raise RedshiftLabError("CSV exceeds byte cap")
    try:
        reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig")))
        headers = reader.fieldnames
        if not headers or len(headers) != len(set(headers)):
            raise RedshiftLabError("CSV requires unique column headers")
        rows = []
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise RedshiftLabError("CSV row length does not match headers")
            rows.append(row)
            if len(rows) > max_rows:
                raise RedshiftLabError("CSV exceeds row cap")
    except (UnicodeError, csv.Error) as exc:
        raise RedshiftLabError("Response is not valid UTF-8 CSV") from exc
    return headers, rows


def _typed(value: str, field: Field):
    value = value.strip()
    if value.lower() in {"", "null", "nan"}:
        if field.nullable:
            return None
        raise RedshiftLabError(f"{field.name}: missing required value")
    if field.dtype == "int64":
        return parse_int64(value, field.name, identifier=field.role == "identity")
    if field.dtype == "boolean":
        if value.lower() not in {"true", "false", "t", "f", "1", "0"}:
            raise RedshiftLabError(f"{field.name}: invalid boolean")
        return value.lower() in {"true", "t", "1"}
    if field.dtype == "float64":
        try:
            return float(value)
        except ValueError as exc:
            raise RedshiftLabError(f"{field.name}: invalid numeric measurement") from exc
    return value


def validate_csv(payload: bytes, cfg: Config) -> dict:
    headers, raw_rows = read_csv(
        payload, max_bytes=cfg.resources.max_response_bytes, max_rows=min(cfg.sample_cap, 100)
    )
    missing = {f.name for f in FIELDS if f.required} - set(headers)
    unknown = set(headers) - set(BY_NAME)
    if missing or unknown:
        raise RedshiftLabError(
            f"Canonical CSV columns: missing={sorted(missing)}, unknown={sorted(unknown)}"
        )
    if not raw_rows:
        raise RedshiftLabError("Probe returned zero rows; catalog access is not verified")
    ids, imaging_ids = set(), set()
    negative = dict.fromkeys(BANDS, 0)
    invalid = dict.fromkeys(BANDS, 0)
    for raw in raw_rows:
        row = {key: _typed(value, BY_NAME[key]) for key, value in raw.items()}
        if row["target_id"] in ids or row["ls_id"] in imaging_ids:
            raise RedshiftLabError(
                "Duplicate target or imaging identity; investigate join cardinality"
            )
        ids.add(row["target_id"])
        imaging_ids.add(row["ls_id"])
        if not math.isfinite(row["ra_deg"]) or not 0 <= row["ra_deg"] < 360:
            raise RedshiftLabError("Invalid RA coordinate")
        if not math.isfinite(row["dec_deg"]) or not -90 <= row["dec_deg"] <= 90:
            raise RedshiftLabError("Invalid Dec coordinate")
        if not math.isfinite(row["z_spec"]) or not cfg.z_min < row["z_spec"] <= cfg.z_max:
            raise RedshiftLabError("Label outside declared restricted probe range")
        if (row["survey"], row["spectype"], row["zwarn"], row["zcat_primary"]) != (
            "main",
            "GALAXY",
            0,
            True,
        ):
            raise RedshiftLabError(
                "Row does not meet declared Main/galaxy/primary/ZWARN probe filters"
            )
        for band in BANDS:
            flux, ivar, trans = (
                row[f"{prefix}_{band}"] for prefix in ("flux", "ivar", "mw_transmission")
            )
            negative[band] += flux is not None and math.isfinite(flux) and flux < 0
            invalid[band] += (
                flux is None
                or ivar is None
                or trans is None
                or not all(math.isfinite(v) for v in (flux, ivar, trans))
                or ivar <= 0
                or not 0 < trans <= 1
            )
    return {
        "status": "structurally_valid_probe_not_scientific_sample",
        "row_count": len(raw_rows),
        "unique_target_count": len(ids),
        "unique_imaging_count": len(imaging_ids),
        "columns": headers,
        "negative_flux_counts": negative,
        "invalid_measurement_counts": invalid,
        "rows_dropped": 0,
        "quality_cuts_status": "initial_flags_only_class_specific_quality_pending_phase02",
    }
