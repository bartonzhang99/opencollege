import { PortfolioWorkspace } from "@/features/portfolio/portfolio-workspace";

export const metadata = {
  title: "Portfolio · OpenCollege",
  description: "Work through shared and school-specific steps for one group of target schools.",
};

export default async function PortfolioPage({
  params,
}: {
  readonly params: Promise<{ portfolioId: string }>;
}) {
  const { portfolioId } = await params;
  return <PortfolioWorkspace portfolioId={portfolioId} />;
}
