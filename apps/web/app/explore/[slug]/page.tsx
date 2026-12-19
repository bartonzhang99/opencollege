import { SchoolDetail } from "@/features/explorer/school-detail";

export default async function SchoolPage({
  params,
}: {
  readonly params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  return <SchoolDetail slug={slug} />;
}
