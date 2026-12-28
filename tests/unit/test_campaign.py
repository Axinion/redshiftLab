from pathlib import Path

import pytest

from redshiftlab.config import load_config
from redshiftlab.data.campaign import load_campaign, run_campaign
from redshiftlab.data.pilot import load_plan
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import digest, json_bytes

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def campaign_case(tmp_path, monkeypatch):
    cfg = load_config(ROOT / "configs/pilot.yaml")
    plan = load_plan(ROOT / "configs/pilot_plan.yaml", cfg)
    parent = tmp_path / "data/raw/parent"
    parent.mkdir(parents=True)
    (parent / "manifest.json").write_bytes(b"{}")
    (parent / "batches.json").write_bytes(json_bytes([{}] * 21))
    monkeypatch.setattr(
        "redshiftlab.data.campaign.load_pilot",
        lambda _: ([], {"complete_cap": False, "row_count": 2750}),
    )
    c = {
        "campaign_version": 1,
        "campaign_id": "child",
        "parent_bundle": "parent",
        "parent_manifest_sha256": digest(b"{}"),
        "sampling_plan_sha256": digest(json_bytes(plan)),
        "target_source_rows": 10000,
        "max_new_source_rows": 7250,
        "max_failed_invocations": 40,
        "max_elapsed_seconds": 2700,
        "pause_after_failure_seconds": 5,
        "max_new_logical_strata": 75,
        "max_transport_attempts_upper_bound": 230,
        "authorization": "Synthetic test only",
    }
    path = tmp_path / "campaign.json"
    path.write_bytes(json_bytes(c))
    return cfg, plan, c, path, tmp_path


@pytest.mark.parametrize(
    "key,value",
    [
        ("max_failed_invocations", 41),
        ("max_elapsed_seconds", 2701),
        ("max_new_source_rows", 7251),
        ("max_new_logical_strata", 76),
        ("max_transport_attempts_upper_bound", 231),
        ("target_source_rows", 10001),
        ("campaign_id", "parent"),
        ("parent_bundle", "../parent"),
        ("max_failed_invocations", True),
        ("parent_manifest_sha256", "wrong"),
        ("sampling_plan_sha256", "wrong"),
        ("authorization", ""),
    ],
)
def test_campaign_rejects_scope_budget_or_lineage_changes(campaign_case, key, value):
    cfg, plan, c, path, root = campaign_case
    path.write_bytes(json_bytes({**c, key: value}))
    with pytest.raises((RedshiftLabError, OSError)):
        load_campaign(path, cfg, plan, root)


def test_campaign_dry_run_creates_no_start_or_network(campaign_case):
    cfg, plan, c, path, root = campaign_case
    result = run_campaign(
        cfg, ROOT / "configs/pilot_plan.yaml", Path("unused-schema"), path, root, execute=False
    )
    assert result["status"] == "dry_run"
    assert result["campaign"] == c
    assert not (root / "data/raw/child-campaign").exists()
