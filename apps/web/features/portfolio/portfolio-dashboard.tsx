"use client";

import type { PortfolioDashboardDto, PortfolioQuickWinDto } from "@opencollege/api-client";
import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorText } from "@/components/ui/error-text";
import { LoadError } from "@/components/ui/load-error";
import { Toast } from "@/components/ui/toast";
import { SignInPrompt } from "@/features/auth/sign-in-prompt";
import { useLanguage } from "@/features/language/language-provider";
import { api } from "@/lib/api";
import { CourseRoadmapSection } from "./course-roadmap";
import { CreatePortfolioDialog } from "./create-portfolio-dialog";
import { MilestoneList } from "./milestone-list";
import { PortfolioCard } from "./portfolio-card";
import { usePortfolioChange, usePortfolios } from "./queries";
import { QuickWinCard } from "./quick-win-card";
import { ReadinessHeading } from "./readiness-heading";
import { ReadinessSummary } from "./readiness-summary";
import { TransferBanner } from "./transfer-banner";
import { useSave } from "./use-save";
import { useStepText } from "./use-step-text";

export function PortfolioDashboard() {
  const { t } = useLanguage();
  const { data: dashboard, isError, refetch } = usePortfolios();

  if (dashboard && !isError) {
    return <LoadedDashboard dashboard={dashboard} />;
  }
  return (
    <div className="page">
      <h1 className="page-title">{t.portfolio.title}</h1>
      {isError ? (
        <LoadError message={t.portfolio.error} onRetry={refetch} />
      ) : (
        <p className="mt-4 text-[15px] text-mute">{t.portfolio.loading}</p>
      )}
    </div>
  );
}

function LoadedDashboard({ dashboard }: { readonly dashboard: PortfolioDashboardDto }) {
  const { t } = useLanguage();
  const changePortfolio = usePortfolioChange();
  const { pending, error, save } = useSave();
  const { praise } = useStepText();
  const [toast, setToast] = useState<string | null>(null);
  const [celebrating, setCelebrating] = useState(false);
  const [creating, setCreating] = useState(false);
  const clearToast = useCallback(() => setToast(null), []);

  const actOnQuickWin = async (quick: PortfolioQuickWinDto) => {
    const status = quick.action === "start" ? "in_progress" : "done";
    const saved = await save(() =>
      changePortfolio((profile) =>
        api().updatePortfolioStep(quick.portfolio_id, quick.step_id, { ...profile, status }),
      ),
    );
    if (saved) {
      const message = praise(saved, quick.step_id);
      setToast(message);
      setCelebrating(message !== null);
    }
  };

  return (
    <div
      className={`page fade-up ${celebrating ? "celebrate" : ""}`}
      onAnimationEnd={() => setCelebrating(false)}
    >
      <p className="mb-3 text-[13px] text-mute">{t.portfolio.heroEyebrow}</p>
      <ReadinessHeading title={t.portfolio.title} percent={dashboard.hero.readiness_pct} />
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.portfolio.subtitle}</p>
      <ReadinessSummary hero={dashboard.hero} />
      <QuickWinCard
        quick={dashboard.quick_win}
        pending={pending}
        celebrating={celebrating}
        onAct={(quick) => void actOnQuickWin(quick)}
      />
      <ErrorText className="mt-4">{error}</ErrorText>
      <Toast message={toast} onDone={clearToast} />

      <section className="mt-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-[22px] font-semibold tracking-tight md:text-[28px]">
            {t.portfolio.portfoliosTitle}
          </h2>
          <Button variant="outline" onClick={() => setCreating(true)}>
            {t.portfolio.create}
          </Button>
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {dashboard.portfolios.map((portfolio) => (
            <PortfolioCard key={portfolio.id} portfolio={portfolio} />
          ))}
        </div>
      </section>

      {dashboard.transfer ? <TransferBanner transfer={dashboard.transfer} /> : null}
      <MilestoneList milestones={dashboard.milestones} />
      <SignInPrompt
        message={t.portfolio.signInPrompt}
        action={t.portfolio.signInAction}
        className="mt-8"
      />
      <CourseRoadmapSection />
      <CreatePortfolioDialog
        open={creating}
        options={dashboard.options}
        onClose={() => setCreating(false)}
      />
    </div>
  );
}
