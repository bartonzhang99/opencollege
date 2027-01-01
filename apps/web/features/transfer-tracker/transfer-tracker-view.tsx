"use client";

import Link from "next/link";
import { Card } from "@/components/ui/card";
import { ErrorText } from "@/components/ui/error-text";
import { LoadError } from "@/components/ui/load-error";
import { useAuth } from "@/features/auth/auth-provider";
import { SignInPrompt } from "@/features/auth/sign-in-prompt";
import { useLanguage } from "@/features/language/language-provider";
import { VISITOR } from "@/lib/owner";
import { CalGetcSection } from "./cal-getc-section";
import { MajorPrepSection } from "./major-prep-section";
import { PlanFields } from "./plan-fields";
import { cycleCalGetcArea, cycleCourse } from "./plan-updates";
import { ProgressMetrics } from "./progress-metrics";
import { TagSection } from "./tag-section";
import { useTransferPlan } from "./use-transfer-plan";

export function TransferTrackerView() {
  const { user } = useAuth();
  // Starts over when someone signs in or out, so that one person's plan is never shown to the next.
  return <TransferTracker key={user?.id ?? VISITOR} />;
}

function TransferTracker() {
  const { t } = useLanguage();
  const {
    options,
    plan,
    loadFailed,
    saveFailed,
    selectionFailed,
    retry,
    updatePlan,
    changeSelection,
    toggleTarget,
  } = useTransferPlan();

  if (!options || !plan) {
    return (
      <div className="page fade-up">
        <h1 className="page-title">{t.transfer.title}</h1>
        {loadFailed ? (
          <LoadError message={t.transfer.error} onRetry={retry} />
        ) : (
          <p className="mt-4 text-[15px] text-mute">{t.transfer.loading}</p>
        )}
      </div>
    );
  }

  return (
    <div className="page fade-up overflow-x-clip">
      <h1 className="page-title">{t.transfer.title}</h1>
      <p className="mt-3 max-w-2xl text-[15px] leading-7 text-mute">{t.transfer.subtitle}</p>
      <Card padding="compact" className="mt-5">
        <p className="text-[14px] leading-6">{t.portfolio.transferBanner}</p>
        <Link href="/plan" className="touch mt-3 inline-flex items-center text-[14px] underline">
          {t.portfolio.openPlan}
        </Link>
      </Card>
      <SignInPrompt
        message={t.transfer.signInPrompt}
        action={t.transfer.signInAction}
        className="mt-6"
      />
      <PlanFields
        options={options}
        plan={plan}
        onSelect={(change) => void changeSelection(change)}
        onToggleTarget={toggleTarget}
        onProgress={(change) => updatePlan((current) => ({ ...current, ...change }))}
      />
      <ErrorText className="mt-3">{selectionFailed ? t.transfer.saveError : null}</ErrorText>
      <ProgressMetrics plan={plan} />
      <ErrorText className="mt-4">{saveFailed ? t.transfer.saveError : null}</ErrorText>
      <MajorPrepSection
        courses={plan.major_prep}
        onCycle={(id) => updatePlan((current) => cycleCourse(current, id), true)}
      />
      <CalGetcSection
        plan={plan}
        onCycle={(id) => updatePlan((current) => cycleCalGetcArea(current, id), true)}
      />
      <TagSection evaluations={plan.tag_evaluations} />
    </div>
  );
}
