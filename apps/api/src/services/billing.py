from src.schemas.api import PricingPlan
from src.shared.localized import localized


class BillingService:
    def list_plans(self) -> list[PricingPlan]:
        return [
            PricingPlan(
                id="free",
                name=localized("Free lookup", "免费查询"),
                priceUsd=0,
                cadence="forever",
                summary=localized(
                    "Verified school and California transfer pages with official citations.",
                    "带官方出处的院校与加州转学页面。",
                ),
            ),
            PricingPlan(
                id="monthly",
                name=localized("Personal counselor", "私人顾问"),
                priceUsd=19,
                cadence="month",
                summary=localized(
                    "Your 24/7 personal college counselor.",
                    "全天候私人升学顾问。",
                ),
            ),
            PricingPlan(
                id="cycle",
                name=localized("Application Cycle Pass", "申请季通行证"),
                priceUsd=99,
                cadence="year",
                summary=localized(
                    "One full application cycle, from school list to F-1 checklist.",
                    "覆盖一个完整申请季，从选校到 F-1 清单。",
                ),
            ),
        ]
