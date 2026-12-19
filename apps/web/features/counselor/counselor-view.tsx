"use client";

import type { CounselorResponseDto } from "@opencollege/api-client";
import { useState } from "react";
import { CitationChip } from "@/components/citation-chip";
import { api } from "@/lib/api";
import { loadProfile } from "@/lib/profile-store";
import { useLanguage } from "@/features/language/language-provider";

type Turn = {
  readonly role: "user" | "counselor";
  readonly text: string;
  readonly response?: CounselorResponseDto;
};

export function CounselorView() {
  const { t, locale } = useLanguage();
  const [input, setInput] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [pending, setPending] = useState(false);

  const ask = async (message: string) => {
    const trimmed = message.trim();
    if (!trimmed || pending) {
      return;
    }
    setPending(true);
    setTurns((current) => [...current, { role: "user", text: trimmed }]);
    setInput("");
    try {
      const profile = loadProfile() ?? undefined;
      const response = await api().counselor({
        message: trimmed,
        locale,
        ...(profile ? { profile } : {}),
      });
      setTurns((current) => [
        ...current,
        { role: "counselor", text: response.answer, response },
      ]);
    } catch {
      setTurns((current) => [
        ...current,
        { role: "counselor", text: t.start.error },
      ]);
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[calc(100vh-8rem)] max-w-3xl flex-col px-5 py-16 fade-up">
      <h1 className="text-[40px] font-semibold tracking-tight">{t.counselor.title}</h1>
      <p className="mt-3 text-[15px] leading-7 text-mute">{t.counselor.subtitle}</p>

      <div className="mt-10 flex-1 space-y-4">
        {turns.length === 0 ? (
          <div className="space-y-2">
            <p className="text-[13px] text-mute">{t.counselor.empty}</p>
            {t.counselor.suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => void ask(suggestion)}
                className="block w-full rounded-2xl border border-line bg-white px-4 py-3 text-left text-[14px] hover:border-ink"
              >
                {suggestion}
              </button>
            ))}
          </div>
        ) : null}
        {turns.map((turn, index) => (
          <article
            key={`${turn.role}-${index}`}
            className={`rounded-3xl px-5 py-4 ${turn.role === "user" ? "bg-ink text-white" : "border border-line bg-white"}`}
          >
            <p className="text-[15px] leading-7">{turn.text}</p>
            {turn.response ? (
              <div className="mt-3 space-y-2">
                <p className="text-[11px] text-mute">
                  {turn.response.mode === "llm" ? t.counselor.live : t.counselor.grounded}
                </p>
                <div className="flex flex-wrap gap-2">
                  {turn.response.citations.map((citation) => (
                    <CitationChip
                      key={citation.sourceUrl + citation.snippet}
                      citation={citation}
                      verifiedLabel={t.citation.verified}
                    />
                  ))}
                </div>
              </div>
            ) : null}
          </article>
        ))}
        {pending ? <p className="text-[13px] text-mute">{t.counselor.thinking}</p> : null}
      </div>

      <form
        className="mt-8 flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          void ask(input);
        }}
      >
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder={t.counselor.placeholder}
          className="field"
        />
        <button type="submit" className="rounded-full bg-ink px-5 text-[14px] text-white">
          {t.counselor.send}
        </button>
      </form>
    </div>
  );
}
