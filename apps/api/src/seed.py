import hashlib
import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.data.catalog import INSTITUTIONS, KB_SOURCES, MAJORS, PATHWAYS
from src.models.orm import Institution, KbSource, Major, Pathway, PipelineRun


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


async def seed_if_empty(session: AsyncSession) -> None:
    existing = await session.execute(select(Institution.id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return

    for major in MAJORS:
        session.add(Major(id=major.id, payload=major.model_dump_json(by_alias=True)))

    for school in INSTITUTIONS:
        session.add(
            Institution(
                id=school.id,
                slug=school.slug,
                kind=school.kind,
                payload=school.model_dump_json(by_alias=True),
            )
        )

    for pathway in PATHWAYS:
        session.add(
            Pathway(
                id=pathway.id,
                college_id=pathway.collegeId,
                university_id=pathway.universityId,
                major_id=pathway.majorId,
                tag_eligible=pathway.tagEligible,
                payload=pathway.model_dump_json(by_alias=True),
            )
        )

    now = datetime.now(UTC).replace(microsecond=0).isoformat()
    for source in KB_SOURCES:
        digest = _hash(source["url"] + source["cycleYear"])
        session.add(
            KbSource(
                id=source["id"],
                name=source["name"],
                url=source["url"],
                cycle_year=source["cycleYear"],
                last_fetched_at=now,
                content_hash=digest,
                diff_status="unchanged",
                confidence=0.93,
                publish_state="published",
                payload=json.dumps(source),
            )
        )

    session.add(
        PipelineRun(
            id="seed-run",
            started_at=now,
            finished_at=now,
            summary=json.dumps({"seeded": True, "sources": len(KB_SOURCES)}),
        )
    )
    await session.commit()
