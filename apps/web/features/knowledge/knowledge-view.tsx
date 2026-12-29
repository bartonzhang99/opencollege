"use client";

import type { KbStatusResponseDto } from "@opencollege/api-client";
import { useCallback, useEffect, useState } from "react";
import { LoadError } from "@/components/load-error";
import { api } from "@/lib/api";
import { useLanguage } from "@/features/language/language-provider";

export function KnowledgeView() {
  const { t } = useLanguage();
  const [data, setData] = useState<KbStatusResponseDto | null>(null);

  const [failed, setFailed] = useState(false);

  const load = useCallback(() => {
    setFailed(false);
    api()
      .knowledge()
      .then(setData)
      .catch(() => setFailed(true));
  }, []);

  useEffect(load, [load]);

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
    <div className="page fade-up">
      <h1 className="page-title">{t.knowledge.title}</h1>
      <p className="mt-3 max-w-2xl text-[16px] leading-7 text-mute">{t.knowledge.subtitle}</p>
      {failed ? <LoadError onRetry={load} /> : null}

      <div className="mt-8 space-y-3 lg:hidden">
        {data?.sources.map((source) => (
          <article key={source.id} className="rounded-3xl border border-line bg-white p-5">
            <a
              href={source.url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-[44px] items-center break-words text-[16px] font-medium"
            >
              {source.name}
            </a>
            <dl className="mt-4 grid grid-cols-2 gap-3 text-[13px]">
              <div>
                <dt className="text-mute">{t.knowledge.cycle}</dt>
                <dd className="mt-1">{source.cycleYear}</dd>
              </div>
              <div>
                <dt className="text-mute">{t.knowledge.diff}</dt>
                <dd className="mt-1">{diffLabel(source.diffStatus)}</dd>
              </div>
              <div>
                <dt className="text-mute">{t.knowledge.confidence}</dt>
                <dd className="mt-1">
                  {source.confidence === null ? "—" : source.confidence.toFixed(2)}
                </dd>
              </div>
              <div>
                <dt className="text-mute">{t.knowledge.state}</dt>
                <dd className="mt-1">{stateLabel(source.publishState)}</dd>
              </div>
              <div className="col-span-2">
                <dt className="text-mute">{t.knowledge.hash}</dt>
                <dd className="mt-1 break-all font-mono text-[12px]">
                  {source.contentHash ?? "—"}
                </dd>
              </div>
            </dl>
          </article>
        ))}
      </div>

      <div className="mt-10 hidden overflow-x-auto rounded-3xl border border-line bg-white lg:block">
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
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex min-h-[44px] items-center hover:underline"
                  >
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
