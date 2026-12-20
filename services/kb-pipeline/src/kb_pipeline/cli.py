import argparse
import json
from pathlib import Path

from kb_pipeline.pipeline import run_pipeline
from kb_pipeline.registry import SOURCES


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenCollege knowledge base pipeline")
    parser.add_argument("--store", default="data/kb-store.json")
    parser.add_argument("--fixtures", default=None)
    parser.add_argument("--source", action="append", dest="sources")
    parser.add_argument("--list-sources", action="store_true")
    args = parser.parse_args()

    if args.list_sources:
        print(json.dumps([source.model_dump() for source in SOURCES], indent=2))
        return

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


if __name__ == "__main__":
    main()
