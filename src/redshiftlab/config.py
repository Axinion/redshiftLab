"""Small, strict configuration contract for bounded Phase 01 operations."""

from dataclasses import asdict, dataclass
from pathlib import Path

import yaml

from redshiftlab.errors import RedshiftLabError

TAP_ENDPOINT = "https://datalab.noirlab.edu/tap/sync"
QUERY_ENDPOINT = "https://datalab.noirlab.edu/query/query"
SCHEMA_ENDPOINT = "https://datalab.noirlab.edu/query/schema"
ENDPOINT = QUERY_ENDPOINT
PHOTOMETRIC_FEATURES = tuple(
    f"{prefix}_{band}"
    for band in ("g", "r", "z", "w1", "w2")
    for prefix in ("flux", "ivar", "mw_transmission")
)


@dataclass(frozen=True)
class Resources:
    max_response_bytes: int = 1_048_576
    timeout_seconds: int = 20
    retries: int = 1
    workers: int = 1
    max_rss_gb: int = 4
    working_disk_gb: int = 5


@dataclass(frozen=True)
class Config:
    schema_version: int
    profile: str
    spectroscopy_release: str
    photometry_release: str
    seed: int
    sample_cap: int
    feature_allowlist: tuple[str, ...]
    resources: Resources
    endpoint: str = ENDPOINT
    metadata_cap: int = 600
    z_min: float = 0.001
    z_max: float = 1.5

    def snapshot(self) -> dict:
        return asdict(self)


def _keys(value: dict, allowed: set[str], context: str) -> None:
    if not isinstance(value, dict) or set(value) - allowed:
        raise RedshiftLabError(f"Unknown keys or invalid mapping in {context}")


def _integer(value: object, low: int, high: int, name: str) -> None:
    if type(value) is not int or not low <= value <= high:
        raise RedshiftLabError(f"{name} must be an integer in [{low}, {high}]")


def load_config(path: Path) -> Config:
    if path.stat().st_size > 65_536:
        raise RedshiftLabError("Configuration exceeds 64 KiB")
    try:
        raw = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        raise RedshiftLabError("Invalid YAML configuration") from exc
    allowed = set(Config.__dataclass_fields__)
    _keys(raw, allowed, "configuration")
    resource_raw = raw.get("resources", {})
    _keys(resource_raw, set(Resources.__dataclass_fields__), "resources")
    try:
        resources = Resources(**resource_raw)
        raw = dict(raw)
        raw["resources"] = resources
        features = raw.get("feature_allowlist")
        if not isinstance(features, list) or not all(isinstance(v, str) for v in features):
            raise RedshiftLabError(
                "feature_allowlist must be an explicit list of photometric fields"
            )
        raw["feature_allowlist"] = tuple(features)
        cfg = Config(**raw)
    except TypeError as exc:
        raise RedshiftLabError("Missing or invalid configuration fields") from exc
    _integer(cfg.schema_version, 1, 1, "schema_version")
    if not isinstance(cfg.profile, str) or cfg.profile not in {"probe", "smoke", "pilot", "core"}:
        raise RedshiftLabError("Unknown profile")
    if (cfg.spectroscopy_release, cfg.photometry_release) != ("DESI_DR1", "LEGACY_DR9"):
        raise RedshiftLabError("v1 pins DESI_DR1 and LEGACY_DR9")
    _integer(cfg.seed, 0, 2**32 - 1, "seed")
    _integer(cfg.sample_cap, 1, 500_000, "sample_cap")
    if cfg.profile == "probe" and cfg.sample_cap > 100:
        raise RedshiftLabError("Phase 01 catalog probe is capped at 100 rows")
    if not cfg.feature_allowlist or len(set(cfg.feature_allowlist)) != len(cfg.feature_allowlist):
        raise RedshiftLabError("Feature allowlist must be nonempty and unique")
    forbidden = set(cfg.feature_allowlist) - set(PHOTOMETRIC_FEATURES)
    if forbidden:
        raise RedshiftLabError(f"Forbidden/non-photometric model inputs: {sorted(forbidden)}")
    if cfg.endpoint not in {TAP_ENDPOINT, QUERY_ENDPOINT}:
        raise RedshiftLabError(
            "Phase 01 uses only the official anonymous NOIRLab query/TAP endpoints"
        )
    _integer(cfg.metadata_cap, 1, 1000, "metadata_cap")
    if (
        type(cfg.z_min) not in (int, float)
        or type(cfg.z_max) not in (int, float)
        or not 0 <= cfg.z_min < cfg.z_max <= 1.5
    ):
        raise RedshiftLabError("Probe redshift bounds must satisfy 0 <= z_min < z_max <= 1.5")
    for name, low, high in (
        ("max_response_bytes", 1024, 2_097_152),
        ("timeout_seconds", 1, 30),
        ("retries", 0, 1),
        ("workers", 1, 2),
        ("max_rss_gb", 1, 4),
        ("working_disk_gb", 1, 5),
    ):
        _integer(getattr(resources, name), low, high, name)
    return cfg
