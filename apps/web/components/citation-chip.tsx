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
      className="inline-flex max-w-full items-center gap-2 rounded-full border border-line bg-paper px-3 py-1.5 text-[11px] leading-5 text-mute transition hover:border-ink hover:text-ink"
    >
      <span className="truncate leading-5">{citation.sourceName}</span>
      <span className="text-line">·</span>
      <span>{citation.cycleYear}</span>
      <span className="text-line">·</span>
      <span>
        {verifiedLabel} {citation.lastVerified}
      </span>
    </a>
  );
}
