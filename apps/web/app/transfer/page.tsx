import { TransferTrackerView } from "@/features/transfer-tracker/transfer-tracker-view";

export const metadata = {
  title: "Transfer tracker · OpenCollege",
  description:
    "Track California community college articulation, Cal-GETC, and UC TAG progress toward UC and CSU transfer.",
};

export default function TransferPage() {
  return <TransferTrackerView />;
}
