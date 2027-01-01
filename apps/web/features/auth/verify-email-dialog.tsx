"use client";

import { ApiError } from "@opencollege/api-client";
import { useState } from "react";
import { Dialog } from "@/components/dialog";
import { api } from "@/lib/api";
import { useAuth } from "@/features/auth/auth-provider";
import { EMAIL_CODE_LENGTH, EmailCodeField } from "@/features/auth/email-code-field";
import { useLanguage } from "@/features/language/language-provider";

export function VerifyEmailDialog() {
  const { t } = useLanguage();
  const { user, closeAuth, refreshUser } = useAuth();
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const run = async (action: () => Promise<void>) => {
    setPending(true);
    setError(null);
    setNotice(null);
    try {
      await action();
    } catch (caught) {
      const status = caught instanceof ApiError ? caught.status : 0;
      const messages: Readonly<Record<number, string>> = {
        400: t.auth.invalidCode,
        429: t.auth.codeTooSoon,
        503: t.auth.emailNotSent,
      };
      setError(messages[status] ?? t.auth.genericError);
    } finally {
      setPending(false);
    }
  };

  const submit = async () => {
    if (code.length !== EMAIL_CODE_LENGTH) {
      setError(t.auth.invalidCode);
      return;
    }
    await run(async () => {
      await api().verifyEmail({ code });
      await refreshUser();
      closeAuth();
    });
  };

  const resend = () =>
    run(async () => {
      await api().sendVerificationCode();
      setCode("");
      setNotice(t.auth.codeSent);
    });

  return (
    <Dialog open title={t.auth.verifyTitle} onClose={closeAuth} error={error}>
      <p className="break-words text-[15px] leading-6 text-mute">
        {t.auth.verifySubtitle.replace("{email}", user?.email ?? "")}
      </p>
      <form
        className="mt-6 space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          void submit();
        }}
      >
        <EmailCodeField value={code} onChange={setCode} />
        <button
          type="submit"
          disabled={pending}
          className="touch inline-flex w-full items-center justify-center rounded-full bg-ink px-5 text-[16px] text-white disabled:opacity-40"
        >
          {t.auth.submitVerify}
        </button>
      </form>
      <p className="mt-3 text-[14px] leading-6" role="status">
        {notice}
      </p>
      <div className="flex flex-wrap justify-center gap-4 text-[14px] text-mute">
        <button type="button" className="touch" disabled={pending} onClick={() => void resend()}>
          {t.auth.resendCode}
        </button>
        <button type="button" className="touch" onClick={closeAuth}>
          {t.auth.verifyLater}
        </button>
      </div>
    </Dialog>
  );
}
