"use client";

import { ApiError, COUNSELOR_MESSAGE_MAX_LENGTH, type CounselorResponseDto } from "@opencollege/api-client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { CitationChip } from "@/components/citation-chip";
import { useAuth } from "@/features/auth/auth-provider";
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
  const { user, signedOut, openAuth, refreshUser } = useAuth();
  const searchParams = useSearchParams();
  const seededQuestion = searchParams.get("q") ?? "";
  const [input, setInput] = useState(seededQuestion);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [pending, setPending] = useState(false);
  const [quotaMessage, setQuotaMessage] = useState<string | null>(null);
  const threadRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (seededQuestion) {
      setInput(seededQuestion);
    }
  }, [seededQuestion]);

  useEffect(() => {
    const thread = threadRef.current;
    if (!thread) {
      return;
    }
    thread.scrollTo({ top: thread.scrollHeight, behavior: "smooth" });
  }, [turns, pending]);

  const ask = async (message: string) => {
    const trimmed = message.trim();
    if (!trimmed || pending) {
      return;
    }
    setPending(true);
    setQuotaMessage(null);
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
      if (user) {
        await refreshUser();
      }
    } catch (caught) {
      if (caught instanceof ApiError && caught.quota) {
        setQuotaMessage(
          caught.quota.plan_tier === "anonymous"
            ? t.counselorQuota.anonymous
            : t.counselorQuota.free,
        );
        setTurns((current) => current.slice(0, -1));
      } else {
        setTurns((current) => [
          ...current,
          { role: "counselor", text: t.counselor.error },
        ]);
      }
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="counselor-shell mx-auto flex w-full max-w-3xl flex-col px-4 fade-up sm:px-5">
      <div className="shrink-0 pt-5 md:pt-8">
        <h1 className="text-[28px] font-semibold tracking-tight md:text-[32px]">{t.counselor.title}</h1>
        <p className="mt-2 text-[15px] leading-6 text-mute">{t.counselor.subtitle}</p>
      </div>

      <div ref={threadRef} className="counselor-thread mt-4 min-h-0 flex-1 space-y-3 overflow-y-auto pb-3">
        {turns.length === 0 ? (
          <div className="space-y-2">
            <p className="text-[13px] text-mute">{t.counselor.empty}</p>
            {t.counselor.suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => void ask(suggestion)}
                className="block min-h-[44px] w-full rounded-2xl border border-line bg-white px-4 py-3 text-left text-[15px] hover:border-ink"
              >
                {suggestion}
              </button>
            ))}
          </div>
        ) : null}
        {turns.map((turn, index) => (
          <article
            key={`${turn.role}-${index}`}
            className={`max-w-[92%] rounded-3xl px-4 py-3 sm:px-5 sm:py-4 ${
              turn.role === "user" ? "ml-auto bg-ink text-white" : "border border-line bg-white"
            }`}
          >
            <p className="break-words text-[15px] leading-7">{turn.text}</p>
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
        {quotaMessage ? (
          <div className="rounded-3xl border border-line bg-white px-4 py-4">
            <p className="text-[15px] font-medium">{t.counselorQuota.title}</p>
            <p className="mt-2 text-[14px] leading-6 text-mute">{quotaMessage}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {signedOut ? (
                <button
                  type="button"
                  onClick={() => openAuth("signup")}
                  className="touch inline-flex items-center rounded-full bg-ink px-4 text-[14px] text-white"
                >
                  {t.counselorQuota.createAccount}
                </button>
              ) : null}
              <Link
                href="/pricing"
                className="touch inline-flex items-center rounded-full border border-line px-4 text-[14px]"
              >
                {t.counselorQuota.upgrade}
              </Link>
            </div>
          </div>
        ) : null}
      </div>

      <form
        className="counselor-composer sticky bottom-0 z-30 -mx-4 shrink-0 border-t border-line/80 bg-paper/95 px-4 pt-3 backdrop-blur-xl sm:-mx-5 sm:px-5"
        onSubmit={(event) => {
          event.preventDefault();
          void ask(input);
        }}
      >
        <div className="flex items-center gap-2">
          <input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder={t.counselor.placeholder}
            className="field min-w-0"
            maxLength={COUNSELOR_MESSAGE_MAX_LENGTH}
            enterKeyHint="send"
            autoComplete="off"
          />
          <button
            type="submit"
            className="touch shrink-0 rounded-full bg-ink px-4 text-[15px] text-white"
          >
            {t.counselor.send}
          </button>
        </div>
      </form>
    </div>
  );
}
