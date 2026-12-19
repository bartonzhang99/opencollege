from src.schemas.api import LocalizedText, PricingPlan


def L(en: str, zh: str) -> LocalizedText:
    return LocalizedText.model_validate({"en": en, "zh-Hans": zh})


class BillingService:
    def list_plans(self) -> list[PricingPlan]:
        return [
            PricingPlan(
                id="free",
                name=L("Free lookup", "免费查询"),
                priceUsd=0,
                cadence="forever",
                summary=L(
                    "Verified school and California transfer pages with official citations.",
                    "带官方出处的院校与加州转学页面。",
                ),
            ),
            PricingPlan(
                id="monthly",
                name=L("Personal counselor", "私人顾问"),
                priceUsd=19,
                cadence="month",
                summary=L(
                    "Your 24/7 personal college counselor.",
                    "全天候私人升学顾问。",
                ),
            ),
            PricingPlan(
                id="cycle",
                name=L("Application Cycle Pass", "申请季通行证"),
                priceUsd=99,
                cadence="year",
                summary=L(
                    "One full application cycle, from school list to F-1 checklist.",
                    "覆盖一个完整申请季，从选校到 F-1 清单。",
                ),
            ),
        ]
