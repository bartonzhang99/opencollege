from __future__ import annotations

from pathlib import Path

from kb_pipeline.connectors.base import Claim, ConnectorResult, SourceUnavailableError
from kb_pipeline.connectors.registry import ConnectorRegistry, default_registry
from kb_pipeline.connectors.scorecard import ScorecardMismatchError
from kb_pipeline.platform_store import PlatformStore
from kb_pipeline.quality import QualityGateRunner, QualityReport
from kb_pipeline.resolver import ResolverEngine


def run_ingest(
    *,
    connector_name: str = "all",
    school: str | None = None,
    dry_run: bool = False,
    store: PlatformStore | None = None,
    registry: ConnectorRegistry | None = None,
) -> ConnectorResult:
    registry = registry or default_registry()
    connectors = registry.all() if connector_name == "all" else [registry.get(connector_name)]
    result = ConnectorResult()
    for connector in connectors:
        for item in connector.discover(school):
            try:
                fetched = connector.fetch(item)
            except SourceUnavailableError as error:
                result.skipped[connector.connector_id] = str(error)
                break
            try:
                extracted = connector.extract(fetched)
                claims = connector.emit_claims(extracted)
            except ScorecardMismatchError:
                continue
            result.snapshots.append(fetched)
            result.claims.extend(claims)
            if store is not None and not dry_run and fetched.http_status < 400:
                snapshot_id = store.upsert_snapshot(fetched)
                for claim in claims:
                    store.insert_claim(snapshot_id, claim)
    return result


def run_resolve(
    *,
    release_tag: str = "local",
    dry_run: bool = False,
    store: PlatformStore | None = None,
    claims: list[Claim] | None = None,
    previous: dict | None = None,
) -> tuple[dict, QualityReport]:
    claims = claims if claims is not None else (store.list_all_claims() if store is not None else [])
    if previous is None and store is not None:
        previous = store.latest_resolved()
    resolver = ResolverEngine()
    resolved = resolver.resolve(claims)
    gated, report = QualityGateRunner().evaluate(claims, resolved, previous)
    resolved = resolver.resolve(gated)
    blocking = bool(report.flagged)
    if store is not None and not dry_run:
        store.publish_release(
            version_tag=release_tag if not blocking else f"{release_tag}-blocked",
            resolved=resolved,
            claim_count=len(gated),
            quarantined_count=sum(1 for claim in gated if claim.quarantined),
            quality_report={"passed": report.passed, "flagged": report.flagged},
            status="failed" if blocking else "published",
        )
        if blocking:
            raise RuntimeError("quality gates blocked Gold publication: " + "; ".join(report.flagged))
    return resolved, report


def export_dataset(*, fmt: str, output: Path, store: PlatformStore) -> None:
    if fmt == "sqlite":
        store.export_sqlite(output)
        return
    if fmt == "parquet":
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
        except ImportError as error:
            raise RuntimeError("parquet export requires optional pyarrow") from error
        claims = store.list_claims()
        table = pa.table(
            {
                "institution_slug": [claim.institution_slug for claim in claims],
                "field_key": [claim.field_key for claim in claims],
                "source_tier": [claim.source_tier for claim in claims],
                "source_url": [claim.source_url for claim in claims],
            }
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(table, output)
        return
    raise ValueError(f"unsupported export format: {fmt}")
