import type { PortfolioMutationDto } from "@opencollege/api-client";
import { localize } from "@opencollege/shared";
import { useLanguage } from "@/features/language/language-provider";
import { fill } from "@/lib/fill";

export function useStepText() {
  const { t, locale } = useLanguage();
  return {
    /** How long a step takes and how many schools it helps. */
    effort: ({ minutes, schools_moved: moved }: { minutes: number; schools_moved: number }) => {
      const schools =
        moved === 1 ? t.portfolio.schoolsMovedOne : fill(t.portfolio.schoolsMoved, { count: moved });
      return `${fill(t.portfolio.minutes, { count: minutes })} · ${schools}`;
    },
    /** What to celebrate after a step changed: a new milestone, or the finished step. */
    praise: (saved: PortfolioMutationDto, stepId: string): string | null => {
      const milestone = saved.dashboard.milestones.find((item) =>
        saved.unlocked_milestone_keys.includes(item.key),
      );
      if (milestone) {
        return fill(t.portfolio.milestoneUnlocked, { name: localize(milestone.title, locale) });
      }
      const step = saved.workspace?.steps.find((item) => item.id === stepId);
      if (step?.status !== "done") {
        return null;
      }
      return step.schools_moved > 1
        ? fill(t.portfolio.niceShared, { count: step.schools_moved })
        : t.portfolio.niceOne;
    },
  };
}
