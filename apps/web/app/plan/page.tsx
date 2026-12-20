import { ApplicationPlanView } from "@/features/application-plan/application-plan-view";

export const metadata = {
  title: "My Plan · OpenCollege",
  description: "A bilingual application workspace for undergraduate and California community college transfer deadlines.",
};

export default function PlanPage() {
  return <ApplicationPlanView />;
}
