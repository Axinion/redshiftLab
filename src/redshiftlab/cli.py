"""Bounded scientific workflow through Phase04; later phases remain disabled."""

import argparse
import json
import re
import sys
import time
from pathlib import Path

from redshiftlab import __version__
from redshiftlab.config import load_config
from redshiftlab.data.manual import import_manual
from redshiftlab.data.probe import (
    catalog_query,
    live_catalog,
    live_schema,
    load_snapshot,
    metadata_plan,
    parse_metadata,
    require_probe,
)
from redshiftlab.data.schema import contract, validate_csv
from redshiftlab.errors import InvalidResponseError, PhaseBoundaryError, RedshiftLabError
from redshiftlab.provenance import (
    create_bundle,
    json_bytes,
    read_bounded,
    runtime_context,
    verify_bundle,
)

LATER_COMMANDS = {
    "calibrate": "06",
    "population": "07",
    "report": "08",
    "export-web": "09",
}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="RedshiftLab — bounded scientific workflow (Phases 01–04)"
    )
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("schema", "fetch", "validate"):
        q = sub.add_parser(command)
        q.add_argument("--config", type=Path, default=Path("configs/probe.yaml"))
        if command != "validate":
            q.add_argument("--execute", action="store_true", help="Perform the bounded operation")
            q.add_argument("--dry-run", action="store_true", help="Read-only plan (the default)")
            q.add_argument("--project-root", type=Path, default=Path.cwd())
            q.add_argument("--run-id")
        if command == "schema":
            q.add_argument(
                "--live", action="store_true", help="Plan/request official column metadata"
            )
        elif command == "fetch":
            q.add_argument("--schema", type=Path, help="Successful live bundle's schema.json")
            q.add_argument("--import-csv", type=Path, help="Import a canonical manual CSV offline")
            q.add_argument("--query-file", type=Path)
            q.add_argument("--source-url")
            q.add_argument("--retrieved-at")
            q.add_argument(
                "--synthetic", action="store_true", help="Label imported data as synthetic"
            )
        else:
            q.add_argument("--input", required=True, type=Path)
    q = sub.add_parser(
        "reproduce", help="Offline probe or pilot provenance and physics reproduction"
    )
    q.add_argument("--bundle", required=True, type=Path)
    for command in ("pilot-fetch", "pilot-seal"):
        q = sub.add_parser(command, help="Phase 02 bounded acquisition or offline partial seal")
        q.add_argument("--config", type=Path, default=Path("configs/pilot.yaml"))
        q.add_argument("--plan", type=Path, required=True)
        q.add_argument("--schema", type=Path, required=True)
        q.add_argument("--run-id", required=True)
        q.add_argument("--project-root", type=Path, default=Path.cwd())
        q.add_argument("--execute", action="store_true")
        q.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("pilot-continue", help="Bounded campaign preserving a sealed pilot prefix")
    q.add_argument("--config", type=Path, default=Path("configs/pilot.yaml"))
    q.add_argument("--plan", type=Path, required=True)
    q.add_argument("--schema", type=Path, required=True)
    q.add_argument("--campaign", type=Path, required=True)
    q.add_argument("--project-root", type=Path, default=Path.cwd())
    q.add_argument("--execute", action="store_true")
    q.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("frame-fetch", help="Phase 03 bounded unexposed split frame")
    q.add_argument("--config", type=Path, default=Path("configs/core.yaml"))
    q.add_argument("--plan", type=Path, required=True)
    q.add_argument("--schema", type=Path, required=True)
    q.add_argument("--project-root", type=Path, default=Path.cwd())
    q.add_argument("--execute", action="store_true")
    q.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("split", help="Phase 03 frozen whole-sky and source-selection benchmark")
    q.add_argument("--input", type=Path, required=True)
    q.add_argument("--config", type=Path, default=Path("configs/phase03_split.json"))
    q.add_argument("--pilot", type=Path, default=Path("data/processed/phase02-physics-v2"))
    q.add_argument("--project-root", type=Path, default=Path.cwd())
    q.add_argument("--execute", action="store_true")
    q.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("official-fetch", help="Phase 03 bounded official DR1/DR9 FITS frame")
    q.add_argument("--plan", type=Path, required=True)
    q.add_argument("--project-root", type=Path, default=Path.cwd())
    q.add_argument("--execute", action="store_true")
    q.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("prepare", help="Phase 02 physical transforms and pilot audit")
    q.add_argument("--input", type=Path, required=True)
    q.add_argument("--run-id", required=True)
    q.add_argument("--project-root", type=Path, default=Path.cwd())
    q.add_argument("--execute", action="store_true")
    q.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("train", help="Phase04 baselines on train/validation only")
    q.add_argument("--config", type=Path, default=Path("configs/phase04.json"))
    q.add_argument("--project-root", type=Path, default=Path.cwd())
    q.add_argument("--run-id", help="New immutable run identity for explicit refits")
    q.add_argument("--profile", action="store_true", help="1000/256 engineering profile only")
    q.add_argument("--execute", action="store_true")
    q.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("evaluate", help="Phase04 validation replay; final test remains closed")
    q.add_argument("--bundle", required=True, type=Path)
    q.add_argument("--project-root", type=Path, default=Path.cwd())
    q.add_argument("--role", choices=("validation", "test"), default="validation")
    for command, phase in LATER_COMMANDS.items():
        sub.add_parser(command, help=f"Not implemented; belongs to Phase {phase}")
    return p


def _print(value: dict, *, error: bool = False) -> None:
    print(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False),
        file=sys.stderr if error else sys.stdout,
    )


def run(args: argparse.Namespace) -> dict:
    if args.command in LATER_COMMANDS:
        raise PhaseBoundaryError(
            f"{args.command} is not implemented; requires Phase {LATER_COMMANDS[args.command]}"
        )
    if args.command == "train":
        from redshiftlab.models.experiment import run_baselines

        if args.execute and args.dry_run:
            raise RedshiftLabError("Choose --execute or --dry-run")
        return run_baselines(
            args.config,
            args.project_root,
            execute=args.execute,
            profile=args.profile,
            run_id=args.run_id,
        )
    if args.command == "evaluate":
        from redshiftlab.models.experiment import reproduce_baselines

        if args.role != "validation":
            raise PhaseBoundaryError("Final test remains closed until Phase08")
        return reproduce_baselines(args.bundle, args.project_root)
    if args.command == "official-fetch":
        from redshiftlab.data.fits_frame import fetch_official_frame

        if args.execute and args.dry_run:
            raise RedshiftLabError("Choose --execute or --dry-run")
        return fetch_official_frame(args.plan, args.project_root, execute=args.execute)
    if args.command == "split":
        from redshiftlab.splits.bundle import create_benchmark

        if args.execute and args.dry_run:
            raise RedshiftLabError("Choose --execute or --dry-run")
        return create_benchmark(
            args.input, args.config, args.pilot, args.project_root, execute=args.execute
        )
    if args.command == "frame-fetch":
        from redshiftlab.data.frame import fetch_frame

        if args.execute and args.dry_run:
            raise RedshiftLabError("Choose --execute or --dry-run")
        return fetch_frame(
            load_config(args.config),
            args.plan,
            args.schema,
            args.project_root,
            execute=args.execute,
        )
    if args.command == "pilot-continue":
        from redshiftlab.data.campaign import run_campaign

        if args.execute and args.dry_run:
            raise RedshiftLabError("Choose --execute or --dry-run")
        return run_campaign(
            load_config(args.config),
            args.plan,
            args.schema,
            args.campaign,
            args.project_root,
            execute=args.execute,
        )
    if args.command in {"pilot-fetch", "pilot-seal"}:
        from redshiftlab.data.pilot import fetch_pilot, seal_partial_pilot

        if args.execute and args.dry_run:
            raise RedshiftLabError("Choose --execute or --dry-run")
        operation = fetch_pilot if args.command == "pilot-fetch" else seal_partial_pilot
        return operation(
            load_config(args.config),
            args.plan,
            args.schema,
            args.project_root,
            args.run_id,
            execute=args.execute,
        )
    if args.command == "prepare":
        from redshiftlab.pipeline import prepare

        if args.execute and args.dry_run:
            raise RedshiftLabError("Choose --execute or --dry-run")
        return prepare(args.input, args.project_root, args.run_id, execute=args.execute)
    if args.command == "reproduce":
        kind = json.loads(read_bounded(args.bundle / "manifest.json", 65536)).get("kind")
        if kind == "baseline_validation_run":
            from redshiftlab.models.experiment import reproduce_baselines

            return reproduce_baselines(args.bundle, args.bundle.resolve().parents[1])
        if kind == "spatial_selection_benchmark":
            from redshiftlab.splits.bundle import verify_benchmark

            return verify_benchmark(args.bundle)
        if kind == "frame_index":
            from redshiftlab.data.frame import load_frame

            rows, manifest = load_frame(args.bundle, args.bundle.resolve().parents[2])
            return {
                "status": "verified",
                "kind": kind,
                "source_rows": len(rows),
                "scope": "Automated frame schema/query/ID validation; no outcome EDA",
            }
        if kind == "pilot_index":
            from redshiftlab.data.pilot import load_pilot

            rows, manifest = load_pilot(args.bundle)
            return {
                "status": "verified",
                "kind": kind,
                "row_count": len(rows),
                "scope": "Offline pilot provenance, deterministic query and join audit",
            }
        if kind == "physics_pilot":
            from redshiftlab.pipeline import reproduce

            return reproduce(args.bundle)
        manifest = verify_bundle(args.bundle)
        if manifest.get("status") != "success":
            raise RedshiftLabError(
                "Failure bundle verifies provenance only; no successful acquisition"
            )
        cfg = load_config(args.bundle / "config.json")
        payload = read_bounded(args.bundle / "response.csv", cfg.resources.max_response_bytes)
        if manifest["kind"] == "schema_probe":
            observed = parse_metadata(payload, cfg)
            saved = json.loads((args.bundle / "schema.json").read_text())
            if observed != saved:
                raise RedshiftLabError("Schema reproduction mismatch")
        elif manifest["kind"] in {"catalog_probe", "manual_import"}:
            observed = validate_csv(payload, cfg)
            if observed != manifest["validation"]:
                raise RedshiftLabError("Validation reproduction mismatch")
        else:
            raise RedshiftLabError("Unknown bundle kind")
        return {
            "status": "verified",
            "kind": manifest["kind"],
            "evidence_kind": manifest.get("evidence_kind", "live_probe"),
            "scope": "Phase01 integrity/schema revalidation, not scientific reproduction",
        }
    cfg = load_config(args.config)
    if args.command == "validate":
        require_probe(cfg)
        return validate_csv(read_bounded(args.input, cfg.resources.max_response_bytes), cfg)
    require_probe(cfg)
    if args.execute and args.dry_run:
        raise RedshiftLabError("Choose --execute or --dry-run, not both")
    if args.execute and not args.run_id:
        raise RedshiftLabError("--execute requires an explicit unique --run-id")
    if args.execute:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.run_id):
            raise RedshiftLabError("Invalid run-id")
        if not args.project_root.is_dir():
            raise RedshiftLabError("Project root must already exist")
        if (args.project_root / "data" / "raw" / args.run_id).exists():
            raise RedshiftLabError(
                "Run already exists; choose a new run-id without overwriting evidence"
            )
    if args.command == "schema":
        if not args.live:
            if args.execute:
                raise RedshiftLabError(
                    "Use schema --live --execute for actual metadata acquisition"
                )
            return contract()
        if not args.execute:
            return {
                "status": "dry_run",
                "endpoint": cfg.endpoint,
                "request_plan": metadata_plan(cfg),
                "row_cap": cfg.metadata_cap,
                "byte_cap": cfg.resources.max_response_bytes,
            }
        bundle = live_schema(cfg, args.project_root, args.run_id)
    else:
        if args.import_csv:
            if args.schema:
                raise RedshiftLabError("Choose live fetch with --schema or --import-csv")
            if not all((args.query_file, args.source_url, args.retrieved_at)):
                raise RedshiftLabError(
                    "Manual import requires --query-file, --source-url, --retrieved-at"
                )
            if not args.execute:
                return {
                    "status": "dry_run",
                    "mode": "manual_import",
                    "row_cap": cfg.sample_cap,
                    "evidence_kind": "synthetic_fixture"
                    if args.synthetic
                    else "manual_catalog_probe",
                }
            bundle = import_manual(
                cfg,
                args.project_root,
                args.run_id,
                args.import_csv,
                args.query_file,
                args.source_url,
                args.retrieved_at,
                synthetic=args.synthetic,
            )
        else:
            if args.synthetic or args.query_file or args.source_url or args.retrieved_at:
                raise RedshiftLabError("Manual-provenance flags require --import-csv")
            if not args.schema:
                if args.execute:
                    raise RedshiftLabError(
                        "Live catalog fetch requires --schema from a verified live metadata bundle"
                    )
                return {
                    "status": "dry_run",
                    "row_cap": cfg.sample_cap,
                    "next_step": "schema --live --execute; then pass its verified schema.json",
                }
            snapshot = load_snapshot(args.schema, cfg)
            query, mapping = catalog_query(cfg, snapshot)
            if not args.execute:
                return {
                    "status": "dry_run",
                    "query": query,
                    "mapping": mapping,
                    "row_cap": cfg.sample_cap,
                    "endpoint": cfg.endpoint,
                }
            bundle = live_catalog(cfg, args.project_root, args.run_id, args.schema)
    manifest = verify_bundle(bundle)
    return {
        "status": "success",
        "bundle": str(bundle),
        "kind": manifest["kind"],
        "row_count": manifest["row_count"],
        "evidence_kind": manifest.get("evidence_kind", "live_probe"),
    }


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    started = time.monotonic()
    try:
        _print(run(args))
        return 0
    except (RedshiftLabError, OSError, ValueError) as exc:
        failure = {"status": "error", "error_type": type(exc).__name__, "message": str(exc)}
        if (
            getattr(args, "execute", False)
            and not getattr(args, "dry_run", False)
            and getattr(args, "run_id", None)
            and args.command in {"schema", "fetch"}
        ):
            try:
                cfg = load_config(args.config)
                root = args.project_root
                files = {"config.json": json_bytes(cfg.snapshot())}
                if isinstance(exc, InvalidResponseError):
                    files["response.bin"] = exc.body
                if args.command == "schema" and getattr(args, "live", False):
                    files["request.json"] = json_bytes(metadata_plan(cfg))
                elif args.command == "fetch" and getattr(args, "schema", None):
                    try:
                        snapshot = load_snapshot(args.schema, cfg)
                        query, mapping = catalog_query(cfg, snapshot)
                        files["query.sql"] = query.encode()
                        files["mapping.json"] = json_bytes(mapping)
                    except (RedshiftLabError, OSError, ValueError):
                        pass
                bundle = create_bundle(
                    root,
                    args.run_id,
                    files,
                    {
                        "kind": "failed_probe_or_import",
                        "status": "failed",
                        "failure": failure,
                        "command": args.command,
                        "runtime": runtime_context(root),
                        "source_url": cfg.endpoint,
                        "sampling_design": "no verified catalog sample",
                        "elapsed_seconds": time.monotonic() - started,
                    },
                )
                failure["failure_bundle"] = str(bundle)
            except (RedshiftLabError, OSError, ValueError):
                pass  # Never overwrite existing evidence to record a second failure.
        _print(failure, error=True)
        return 2
