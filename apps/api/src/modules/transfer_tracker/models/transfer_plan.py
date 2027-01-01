from collections.abc import Mapping

from sqlalchemy import Boolean, Float, ForeignKey, Integer, ScalarSelect, String, Text, UniqueConstraint, select
from sqlalchemy.orm import Mapped, mapped_column, object_session, relationship

from src.modules.transfer_tracker.dtos.plan import CourseStatus, RequirementKind
from src.shared.entity import BaseEntity, one_of
from src.shared.history import HistoryTracked, ProfileHistoryEntity


class TransferPlanHistory(ProfileHistoryEntity):
    __tablename__ = "transfer_plans_history"


class TransferPlanSchoolHistory(ProfileHistoryEntity):
    __tablename__ = "transfer_plan_schools_history"


class TransferPlanRequirementHistory(ProfileHistoryEntity):
    __tablename__ = "transfer_plan_requirements_history"


class TransferPlanRecord(HistoryTracked, BaseEntity):
    __tablename__ = "transfer_plans"
    __history_model__ = TransferPlanHistory

    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("student_profiles.id", ondelete="CASCADE"), unique=True, index=True
    )
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    cc_id: Mapped[str] = mapped_column(String(64))
    major_slug: Mapped[str] = mapped_column(String(64))
    current_gpa: Mapped[float] = mapped_column(Float, default=0.0)
    completed_transferable_units: Mapped[float] = mapped_column(Float, default=0.0)
    english_completed_count: Mapped[int] = mapped_column(Integer, default=0)
    math_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    # Replaced by the two tables below. Still written, but never read, so that the previous release
    # keeps working after a rollback. Drop them in the next release.
    target_school_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    course_statuses_json: Mapped[str] = mapped_column(Text, default="{}")
    cal_getc_statuses_json: Mapped[str] = mapped_column(Text, default="{}")

    schools: Mapped[list["TransferPlanSchoolRecord"]] = relationship(
        order_by="TransferPlanSchoolRecord.sort_order",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    requirements: Mapped[list["TransferPlanRequirementRecord"]] = relationship(
        order_by="TransferPlanRequirementRecord.requirement_key",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )

    def history_owner(self) -> Mapping[str, str]:
        return {"profile_id": self.profile_id}


def _profile_of(row: "TransferPlanSchoolRecord | TransferPlanRequirementRecord") -> str | ScalarSelect[str]:
    # Deleting a plan deletes its rows in the same flush, so by now a query may not find the plan.
    session = object_session(row)
    plan = session.identity_map.get(session.identity_key(TransferPlanRecord, row.plan_id)) if session else None
    if plan is not None:
        return str(plan.profile_id)
    return select(TransferPlanRecord.profile_id).where(TransferPlanRecord.id == row.plan_id).scalar_subquery()


class TransferPlanSchoolRecord(HistoryTracked, BaseEntity):
    __tablename__ = "transfer_plan_schools"
    __history_model__ = TransferPlanSchoolHistory
    __table_args__ = (UniqueConstraint("plan_id", "school_id", name="uq_transfer_plan_school"),)

    plan_id: Mapped[str] = mapped_column(String(36), ForeignKey("transfer_plans.id", ondelete="CASCADE"))
    school_id: Mapped[str] = mapped_column(String(64), index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    def history_owner(self) -> Mapping[str, str | ScalarSelect[str]]:
        return {"profile_id": _profile_of(self)}


class TransferPlanRequirementRecord(HistoryTracked, BaseEntity):
    """A student's progress on one major preparation course or one Cal-GETC area."""

    __tablename__ = "transfer_plan_requirements"
    __history_model__ = TransferPlanRequirementHistory
    __table_args__ = (
        UniqueConstraint("plan_id", "kind", "requirement_key", name="uq_transfer_plan_requirement"),
        one_of("kind", RequirementKind),
        one_of("status", CourseStatus),
    )

    plan_id: Mapped[str] = mapped_column(String(36), ForeignKey("transfer_plans.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(16))
    # The catalog's id for the course or area, such as "calc-1" or "1A".
    requirement_key: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(24))
    grade: Mapped[str | None] = mapped_column(String(8), nullable=True)

    def history_owner(self) -> Mapping[str, str | ScalarSelect[str]]:
        return {"profile_id": _profile_of(self)}
