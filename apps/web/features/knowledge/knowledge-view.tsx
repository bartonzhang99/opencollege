"use client";

import type { KbStatusResponseDto } from "@opencollege/api-client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useLanguage } from "@/features/language/language-provider";

export function KnowledgeView() {
  const { t } = useLanguage();
  const [data, setData] = useState<KbStatusResponseDto | null>(null);

  useEffect(() => {
    api()
      .knowledge()
      .then(setData)
      .catch(() => setData(null));
  }, []);

  const diffLabel = (status: string) => {
    if (status === "unchanged") return t.knowledge.unchanged;
    if (status === "changed") return t.knowledge.changed;
    if (status === "new") return t.knowledge.new;
    return t.knowledge.error;
  };

  const stateLabel = (state: string) => {
    if (state === "published") return t.knowledge.published;
    if (state === "review") return t.knowledge.review;
    return t.knowledge.rejected;
  };

  return (
    <div className="mx-auto max-w-6xl px-5 py-16 fade-up">
      <h1 className="text-[40px] font-semibold tracking-tight">{t.knowledge.title}</h1>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.knowledge.subtitle}</p>

      <p className="mt-8 text-[12px] text-mute md:hidden">Swipe the table to see every column.</p>
      <div className="mt-3 overflow-x-auto rounded-3xl border border-line bg-white md:mt-10">
        <table className="min-w-full text-left text-[13px]">
          <thead className="border-b border-line text-mute">
            <tr>
              <th className="px-4 py-3 font-medium">{t.knowledge.source}</th>
              <th className="px-4 py-3 font-medium">{t.knowledge.cycle}</th>
              <th className="px-4 py-3 font-medium">{t.knowledge.hash}</th>
              <th className="px-4 py-3 font-medium">{t.knowledge.diff}</th>
              <th className="px-4 py-3 font-medium">{t.knowledge.confidence}</th>
              <th className="px-4 py-3 font-medium">{t.knowledge.state}</th>
            </tr>
          </thead>
          <tbody>
            {data?.sources.map((source) => (
              <tr key={source.id} className="border-b border-line last:border-0">
                <td className="px-4 py-3">
                  <a href={source.url} target="_blank" rel="noreferrer" className="hover:underline">
                    {source.name}
                  </a>
                </td>
                <td className="px-4 py-3 text-mute">{source.cycleYear}</td>
                <td className="px-4 py-3 font-mono text-[12px] text-mute">
                  {source.contentHash ?? "—"}
                </td>
                <td className="px-4 py-3">{diffLabel(source.diffStatus)}</td>
                <td className="px-4 py-3 text-mute">
                  {source.confidence === null ? "—" : source.confidence.toFixed(2)}
                </td>
                <td className="px-4 py-3">{stateLabel(source.publishState)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
