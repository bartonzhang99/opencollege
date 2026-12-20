import { Suspense } from "react";
import { CounselorView } from "@/features/counselor/counselor-view";

export default function CounselorPage() {
  return (
    <Suspense fallback={null}>
      <CounselorView />
    </Suspense>
  );
}
