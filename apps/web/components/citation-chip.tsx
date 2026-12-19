import type { SourceCitation } from "@opencollege/shared";

export function CitationChip({
  citation,
  verifiedLabel,
}: {
  readonly citation: SourceCitation;
  readonly verifiedLabel: string;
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
      <span>{citation.cycleYear}</span>
      <span className="text-line">·</span>
      <span className="break-words">
        {verifiedLabel} {citation.lastVerified}
      </span>
    </a>
  );
}
