"use client";

import { ApiError } from "@opencollege/api-client";
import { useState, type FormEvent } from "react";
import { Dialog } from "@/components/dialog";
import { api } from "@/lib/api";
import { useAuth } from "@/features/auth/auth-provider";
import { claimableProfileId } from "@/features/auth/claimable-profile";
import { EMAIL_CODE_LENGTH, EmailCodeField } from "@/features/auth/email-code-field";
import { useLanguage } from "@/features/language/language-provider";

const PASSWORD_MIN_LENGTH = 8;

export function ResetPasswordDialog() {
  const { t } = useLanguage();
  const { closeAuth, refreshUser, setModalMode } = useAuth();
  const [step, setStep] = useState<"email" | "code">("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const requestCode = async () => {
    if (!email.includes("@")) {
      setError(t.auth.invalidEmail);
      return;
    }
    await api().requestPasswordReset({ email: email.trim() });
    setCode("");
    setStep("code");
  };

  const resetPassword = async () => {
    if (code.length !== EMAIL_CODE_LENGTH) {
      setError(t.auth.invalidCode);
      return;
    }
    if (password.length < PASSWORD_MIN_LENGTH) {
      setError(t.auth.passwordTooShort);
      return;
    }
    const profileId = await claimableProfileId();
    await api().resetPassword({
      email: email.trim(),
      code,
      new_password: password,
      ...(profileId ? { claim_profile_id: profileId } : {}),
    });
    await refreshUser();
    closeAuth();
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      await (step === "email" ? requestCode() : resetPassword());
    } catch (caught) {
      const status = caught instanceof ApiError ? caught.status : 0;
      const messages: Readonly<Record<number, string>> = {
        400: t.auth.invalidCode,
        422: t.auth.invalidEmail,
        429: t.auth.codeTooSoon,
      };
      setError(messages[status] ?? t.auth.genericError);
    } finally {
      setPending(false);
    }
  };

  const goBack = () => {
    setError(null);
    if (step === "code") {
      setStep("email");
    } else {
      setModalMode("signin");
    }
  };

  // The key opens a new dialog for each step, which moves keyboard focus to its first field.
  return (
    <Dialog key={step} open title={t.auth.resetTitle} onClose={closeAuth} error={error}>
      <p className="break-words text-[15px] leading-6 text-mute">
        {step === "email" ? t.auth.resetSubtitle : t.auth.resetCodeSent.replace("{email}", email.trim())}
      </p>
      <form className="mt-6 space-y-4" onSubmit={(event) => void submit(event)}>
        {step === "email" ? (
          <label className="block">
            <span className="mb-2 block text-[13px] text-mute">{t.auth.email}</span>
            <input
              className="field"
              type="email"
              autoComplete="email"
              inputMode="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>
        ) : (
          <>
            <EmailCodeField value={code} onChange={setCode} />
            <label className="block">
              <span className="mb-2 block text-[13px] text-mute">{t.auth.newPassword}</span>
              <input
                className="field"
                type="password"
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
              <span className="mt-2 block text-[12px] text-mute">{t.auth.passwordHint}</span>
            </label>
          </>
        )}
        <button
          type="submit"
          disabled={pending}
          className="touch inline-flex w-full items-center justify-center rounded-full bg-ink px-5 text-[16px] text-white disabled:opacity-40"
        >
          {step === "email" ? t.auth.submitSendCode : t.auth.submitReset}
        </button>
      </form>
      <button type="button" className="touch mt-4 w-full text-[14px] text-mute" onClick={goBack}>
        {step === "email" ? t.auth.backToSignIn : t.auth.sendAnotherCode}
      </button>
    </Dialog>
  );
}
