import argparse
import json
import sys
from pathlib import Path

from kb_pipeline.pipeline import run_pipeline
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


def _run_sync(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Fetch and update KB snapshots")
    parser.add_argument("--school", default=None)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--store", default="data/kb-store.json")
    parser.add_argument("--fixtures", default=None)
    args = parser.parse_args(argv)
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


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "validate":
        raise SystemExit(_run_validate(args[1:]))
    if args and args[0] == "sync":
        raise SystemExit(_run_sync(args[1:]))
    raise SystemExit(_run_legacy(args))


if __name__ == "__main__":
    main()
