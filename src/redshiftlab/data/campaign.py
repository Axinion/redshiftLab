"""Explicit bounded continuation campaigns with immutable parent and deadline lineage."""

import json
import re
import time
from datetime import datetime
from pathlib import Path

from redshiftlab.config import Config
from redshiftlab.data.pilot import fetch_pilot, load_pilot, load_plan
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import (
    create_bundle,
    digest,
    json_bytes,
    read_bounded,
    runtime_context,
    verify_bundle,
)


def load_campaign(path: Path, cfg: Config, plan: dict, root: Path) -> tuple[dict, Path]:
    c = json.loads(read_bounded(path, 65536))
    fields = {
        "campaign_version",
        "campaign_id",
        "parent_bundle",
        "parent_manifest_sha256",
        "sampling_plan_sha256",
        "target_source_rows",
        "max_new_source_rows",
        "max_failed_invocations",
        "max_elapsed_seconds",
        "pause_after_failure_seconds",
        "max_new_logical_strata",
        "max_transport_attempts_upper_bound",
        "authorization",
    }
    if not isinstance(c, dict) or set(c) != fields:
        raise RedshiftLabError("Unexpected campaign fields")
    for key in ("campaign_id", "parent_bundle"):
        if not isinstance(c[key], str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", c[key]
        ):
            raise RedshiftLabError("Invalid campaign/parent identity")
    if c["campaign_id"] == c["parent_bundle"]:
        raise RedshiftLabError("Campaign must not overwrite its parent")
    for key in (
        "campaign_version",
        "target_source_rows",
        "max_new_source_rows",
        "max_failed_invocations",
        "max_elapsed_seconds",
        "pause_after_failure_seconds",
        "max_new_logical_strata",
        "max_transport_attempts_upper_bound",
    ):
        if type(c[key]) is not int:
            raise RedshiftLabError("Campaign budgets must be exact integers")
    parent = root / "data/raw" / c["parent_bundle"]
    if digest((parent / "manifest.json").read_bytes()) != c["parent_manifest_sha256"]:
        raise RedshiftLabError("Campaign parent hash mismatch")
    _, index = load_pilot(parent)
    n = len(json.loads((parent / "batches.json").read_text()))
    if (
        c["campaign_version"] != 1
        or index["complete_cap"]
        or c["sampling_plan_sha256"] != digest(json_bytes(plan))
        or c["target_source_rows"] != cfg.sample_cap
        or c["max_new_source_rows"] != cfg.sample_cap - index["row_count"]
        or c["max_new_logical_strata"] != plan["max_requests"] - n
        or not 1 <= c["max_failed_invocations"] <= 40
        or not 1 <= c["max_elapsed_seconds"] <= 2700
        or not 0 <= c["pause_after_failure_seconds"] <= 5
        or c["max_transport_attempts_upper_bound"]
        != 2 * (c["max_new_logical_strata"] + c["max_failed_invocations"])
        or not isinstance(c["authorization"], str)
        or not c["authorization"].strip()
    ):
        raise RedshiftLabError("Campaign bounds/lineage differ from the frozen pilot")
    return c, parent


def run_campaign(
    cfg: Config,
    plan_path: Path,
    schema_path: Path,
    campaign_path: Path,
    root: Path,
    *,
    execute=False,
) -> dict:
    plan = load_plan(plan_path, cfg)
    c, parent = load_campaign(campaign_path, cfg, plan, root)
    run_id = c["campaign_id"]
    if not execute:
        return {
            "status": "dry_run",
            "campaign": c,
            "preserved_parent": str(parent),
            "scope": "Same sampling plan; verified prefix reused without network",
        }
    start_path = root / "data/raw" / f"{run_id}-campaign"
    if not start_path.exists():
        start_path = create_bundle(
            root,
            f"{run_id}-campaign",
            {
                "campaign.json": json_bytes(c),
                "config.json": json_bytes(cfg.snapshot()),
                "plan.json": json_bytes(plan),
            },
            {
                "kind": "pilot_campaign_start",
                "status": "started",
                "parent_manifest_sha256": c["parent_manifest_sha256"],
                "runtime": runtime_context(root),
            },
        )
    start = verify_bundle(start_path)
    if (
        start.get("kind"),
        (start_path / "campaign.json").read_bytes(),
        (start_path / "config.json").read_bytes(),
        (start_path / "plan.json").read_bytes(),
    ) != ("pilot_campaign_start", json_bytes(c), json_bytes(cfg.snapshot()), json_bytes(plan)):
        raise RedshiftLabError("Existing campaign start differs; deadline cannot be reset")
    deadline = datetime.fromisoformat(start["created_utc"]).timestamp() + c["max_elapsed_seconds"]
    outcome_path = root / "data/raw" / f"{run_id}-outcome"
    if outcome_path.exists():
        verify_bundle(outcome_path)
        return json.loads((outcome_path / "outcome.json").read_text())
    began = time.monotonic()
    result = None
    while result is None:
        failures = len(list((root / "data/raw").glob(f"{run_id}-e*/manifest.json")))
        if (
            failures >= c["max_failed_invocations"]
            or time.time() + 2 * cfg.resources.timeout_seconds + 2 >= deadline
        ):
            result = {
                "status": "budget_exhausted",
                "campaign_id": run_id,
                "failed_invocations": failures,
                "reason": "Failed-request or immutable wall-time cap reached",
                "scope": "Parent remains sealed; new verified batch prefix preserved",
            }
            break
        try:
            result = fetch_pilot(
                cfg,
                plan_path,
                schema_path,
                root,
                run_id,
                execute=True,
                continue_from=parent,
                failed_request_cap=c["max_failed_invocations"],
                deadline_unix=deadline,
            )
        except RedshiftLabError as exc:
            if str(exc) == "Campaign wall-time budget exhausted":
                result = {"status": "budget_exhausted", "campaign_id": run_id, "reason": str(exc)}
            elif str(exc).startswith("Bounded service request failed:"):
                print(
                    json.dumps(
                        {
                            "event": "campaign_request_failure",
                            "campaign_id": run_id,
                            "failure_number": failures + 1,
                            "message": str(exc),
                        }
                    ),
                    flush=True,
                )
                time.sleep(c["pause_after_failure_seconds"])
            else:
                # Validation errors halt; only transport failures are retried.
                raise
    failure_paths = sorted((root / "data/raw").glob(f"{run_id}-e*/manifest.json"))
    batch_paths = sorted((root / "data/raw").glob(f"{run_id}-b*/manifest.json"))
    result.update(
        {
            "campaign_id": run_id,
            "new_failed_invocations": len(failure_paths),
            "parent_bundle": parent.name,
            "parent_manifest_sha256": c["parent_manifest_sha256"],
            "new_successful_logical_batches": len(batch_paths),
            "new_source_rows": sum(
                verify_bundle(p.parent)["audit"]["source_rows"] for p in batch_paths
            ),
            "elapsed_seconds_this_process": time.monotonic() - began,
            "deadline_unix": deadline,
        }
    )
    create_bundle(
        root,
        f"{run_id}-outcome",
        {"outcome.json": json_bytes(result), "campaign.json": json_bytes(c)},
        {
            "kind": "pilot_campaign_outcome",
            "status": result["status"],
            "start_bundle": start_path.name,
            "start_manifest_sha256": digest((start_path / "manifest.json").read_bytes()),
            "runtime": runtime_context(root),
        },
    )
    return result
