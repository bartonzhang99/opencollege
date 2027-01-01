import argparse
import json
import sys
from pathlib import Path

from kb_pipeline.ingest import export_dataset, run_ingest, run_resolve
from kb_pipeline.pipeline import run_pipeline
from kb_pipeline.platform_store import PlatformStore, SchemaMissingError
from kb_pipeline.registry import SOURCES
from kb_pipeline.sources.manifests import source_ids_for_school
from kb_pipeline.validators.catalog import validate_data_dir


def _legacy_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OpenCollege knowledge base pipeline")
    parser.add_argument("--store", default="data/kb-store.json")
    parser.add_argument("--fixtures", default=None)
    parser.add_argument("--source", action="append", dest="sources")
    parser.add_argument("--list-sources", action="store_true")
    return parser


def _run_legacy(argv: list[str]) -> int:
    parser = _legacy_parser()
    args = parser.parse_args(argv)
    if args.list_sources:
        print(json.dumps([source.model_dump() for source in SOURCES], indent=2))
        return 0

    store_path = Path(args.store)
    store_root = store_path.parent if store_path.is_absolute() else Path.cwd()
    fixture_dir = Path(args.fixtures).resolve() if args.fixtures else None
    report = run_pipeline(
        store_path=store_path,
        fixture_dir=fixture_dir,
        source_ids=args.sources,
        store_root=store_root,
    )
    print(report.model_dump_json(indent=2))
    return 0


def _run_validate(_argv: list[str]) -> int:
    report = validate_data_dir()
    print(report.render())
    return 0 if report.ok else 1


def _run_legacy_sync(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Fetch and update KB snapshots")
    parser.add_argument("--school", default=None)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--store", default="data/kb-store.json")
    parser.add_argument("--fixtures", default=None)
    parser.add_argument("--connector", default=None)
    args = parser.parse_args(argv)
    if args.connector:
        return _run_platform_sync(args.connector, args.school, args.dry_run)
    if not args.all and not args.school:
        parser.error("sync requires --school <slug> or --all")
    source_ids = None
    if args.school:
        try:
            source_ids = source_ids_for_school(args.school)
        except KeyError:
            print(f"unknown school or source: {args.school}", file=sys.stderr)
            return 1
    store_path = Path(args.store)
    store_root = store_path.parent if store_path.is_absolute() else Path.cwd()
    fixture_dir = Path(args.fixtures).resolve() if args.fixtures else None
    report = run_pipeline(
        store_path=store_path,
        fixture_dir=fixture_dir,
        source_ids=source_ids,
        store_root=store_root,
        dry_run=args.dry_run,
    )
    print(report.model_dump_json(indent=2))
    return 0


def _run_ingest(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Ingest Bronze snapshots and Silver claims")
    parser.add_argument("--connector", default="all")
    parser.add_argument("--school", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--database", default=None)
    args = parser.parse_args(argv)
    store = None if args.dry_run else PlatformStore(Path(args.database) if args.database else None)
    try:
        result = run_ingest(
            connector_name=args.connector,
            school=args.school,
            dry_run=args.dry_run,
            store=store,
        )
    except KeyError:
        print(f"unknown connector: {args.connector}", file=sys.stderr)
        return 1
    finally:
        if store is not None:
            store.close()
    print(
        json.dumps(
            {"snapshots": len(result.snapshots), "claims": len(result.claims), "skipped": result.skipped},
            indent=2,
        )
    )
    return 1 if args.connector in result.skipped else 0


def _run_resolve(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Resolve Silver claims into a Gold release")
    parser.add_argument("--release-tag", default="local")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--database", default=None)
    args = parser.parse_args(argv)
    store = PlatformStore(Path(args.database) if args.database else None)
    try:
        resolved, report = run_resolve(release_tag=args.release_tag, dry_run=args.dry_run, store=store)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1
    finally:
        store.close()
    print(json.dumps({"institutions": len(resolved), "flagged": report.flagged, "passed": report.passed}, indent=2))
    return 0


def _run_platform_sync(connector: str, school: str | None, dry_run: bool) -> int:
    store = None if dry_run else PlatformStore()
    try:
        ingested = run_ingest(connector_name=connector, school=school, dry_run=dry_run, store=store)
        if connector in ingested.skipped:
            # Resolving zero claims would publish an empty release.
            print(f"{connector}: {ingested.skipped[connector]}", file=sys.stderr)
            return 1
        resolved, report = run_resolve(dry_run=dry_run, store=store, claims=ingested.claims)
    finally:
        if store is not None:
            store.close()
    print(
        json.dumps(
            {
                "snapshots": len(ingested.snapshots),
                "claims": len(ingested.claims),
                "skipped": ingested.skipped,
                "institutions": len(resolved),
                "flagged": report.flagged,
            },
            indent=2,
        )
    )
    return 0


def _run_export(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Export a Gold dataset snapshot")
    parser.add_argument("--format", choices=["sqlite", "parquet"], required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--database", default=None)
    args = parser.parse_args(argv)
    store = PlatformStore(Path(args.database) if args.database else None)
    try:
        export_dataset(fmt=args.format, output=Path(args.output), store=store)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1
    finally:
        store.close()
    print(json.dumps({"exported": args.output, "format": args.format}))
    return 0


def _run(args: list[str]) -> int:
    commands = {
        "validate": _run_validate,
        "ingest": _run_ingest,
        "resolve": _run_resolve,
        "export": _run_export,
        "sync": _run_legacy_sync,
    }
    if args and args[0] in commands:
        return commands[args[0]](args[1:])
    return _run_legacy(args)


def main(argv: list[str] | None = None) -> None:
    try:
        raise SystemExit(_run(list(sys.argv[1:] if argv is None else argv)))
    except SchemaMissingError as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()
