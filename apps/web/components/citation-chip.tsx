import type { SourceCitation } from "@opencollege/shared";

export function CitationChip({
  citation,
  labels,
}: {
  readonly citation: SourceCitation;
  readonly labels: { readonly verified: string; readonly unverified: string };
}) {
  return (
    <a
      href={citation.sourceUrl}
      target="_blank"
      rel="noreferrer"
      className="inline-flex min-h-[44px] max-w-full flex-wrap items-center gap-x-2 gap-y-0.5 rounded-2xl border border-line bg-paper px-3 py-2 text-[12px] leading-5 text-mute transition hover:border-ink hover:text-ink"
    >
      <span className="min-w-0 break-words">{citation.sourceName}</span>
      <span className="text-line">·</span>
      {citation.agreementStatus === "unverified" ? (
        <span className="break-words">{labels.unverified}</span>
      ) : (
        <>
          <span>{citation.cycleYear}</span>
          <span className="text-line">·</span>
          <span className="break-words">
            {labels.verified} {citation.lastVerified}
          </span>
        </>
      )}
    </a>
  );
}
