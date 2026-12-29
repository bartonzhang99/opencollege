"use client";

import { ApiError } from "@opencollege/api-client";
import { useEffect, useState } from "react";
import { Dialog } from "@/components/dialog";
import { api } from "@/lib/api";
import { useLanguage } from "@/features/language/language-provider";
import { useAuth } from "@/features/auth/auth-provider";
import { claimableProfileId } from "@/features/auth/claimable-profile";
import { GoogleSignInButton } from "@/features/auth/google-sign-in-button";
import { ResetPasswordDialog } from "@/features/auth/reset-password-dialog";
import { VerifyEmailDialog } from "@/features/auth/verify-email-dialog";

function googleClientId(): string {
  return process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID?.trim() ?? "";
}

export function AuthModal() {
  const { t, locale } = useLanguage();
  const { modalOpen, modalMode, closeAuth, setModalMode, refreshUser } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const clientId = googleClientId();

  useEffect(() => {
    if (!modalOpen) {
      setError(null);
      setPending(false);
    }
  }, [modalOpen]);

  if (!modalOpen) {
    return null;
  }
  if (modalMode === "verify") {
    return <VerifyEmailDialog />;
  }
  if (modalMode === "reset") {
    return <ResetPasswordDialog />;
  }

  const finishSession = async () => {
    const user = await refreshUser();
    if (modalMode === "signup" && user && !user.email_verified) {
      setModalMode("verify");
    } else {
      closeAuth();
    }
  };

  const submit = async () => {
    const trimmedEmail = email.trim();
    if (!trimmedEmail.includes("@")) {
      setError(t.auth.invalidEmail);
      return;
    }
    if (modalMode === "signup" && password.length < 8) {
      setError(t.auth.passwordTooShort);
      return;
    }
    setPending(true);
    setError(null);
    const profileId = await claimableProfileId();
    try {
      if (modalMode === "signup") {
        await api().register({
          email: trimmedEmail,
          password,
          preferred_locale: locale,
          ...(displayName.trim() ? { display_name: displayName.trim() } : {}),
          ...(profileId ? { claim_profile_id: profileId } : {}),
        });
      } else {
        await api().login({
          email: trimmedEmail,
          password,
          ...(profileId ? { claim_profile_id: profileId } : {}),
        });
      }
      await finishSession();
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 409) {
        setError(t.auth.duplicateEmail);
      } else if (caught instanceof ApiError && caught.status === 401) {
        setError(t.auth.invalidCredentials);
      } else {
        setError(t.auth.genericError);
      }
    } finally {
      setPending(false);
    }
  };

  const submitGoogle = async (idToken: string) => {
    setPending(true);
    setError(null);
    const profileId = await claimableProfileId();
    try {
      await api().loginWithGoogle({
        id_token: idToken,
        preferred_locale: locale,
        ...(profileId ? { claim_profile_id: profileId } : {}),
      });
      await finishSession();
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        setError(t.auth.googleInvalid);
      } else if (caught instanceof ApiError && caught.status === 503) {
        setError(t.auth.googleUnavailable);
      } else {
        setError(t.auth.genericError);
      }
    } finally {
      setPending(false);
    }
  };

  return (
    <Dialog
      open
      title={modalMode === "signup" ? t.auth.createTitle : t.auth.signInTitle}
      onClose={closeAuth}
      error={error}
    >
      <p className="text-[15px] leading-6 text-mute">
        {modalMode === "signup" ? t.auth.createSubtitle : t.auth.signInSubtitle}
      </p>
      {clientId ? (
        <div className="mt-6">
          <GoogleSignInButton
            clientId={clientId}
            locale={locale}
            label={t.auth.continueWithGoogle}
            disabled={pending}
            onCredential={(idToken) => {
              void submitGoogle(idToken);
            }}
            onError={() => setError(t.auth.googleUnavailable)}
          />
          <div className="mt-4 flex items-center gap-3" role="separator" aria-label={t.auth.orDivider}>
            <span className="h-px flex-1 bg-line" />
            <span className="text-[13px] text-mute">{t.auth.orDivider}</span>
            <span className="h-px flex-1 bg-line" />
          </div>
        </div>
      ) : null}

      <form
        className="mt-6 space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          void submit();
        }}
      >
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
        {modalMode === "signup" ? (
          <label className="block">
            <span className="mb-2 block text-[13px] text-mute">{t.auth.displayName}</span>
            <input
              className="field"
              type="text"
              autoComplete="name"
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
            />
          </label>
        ) : null}
        <label className="block">
          <span className="mb-2 block text-[13px] text-mute">{t.auth.password}</span>
          <input
            className="field"
            type="password"
            autoComplete={modalMode === "signup" ? "new-password" : "current-password"}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          {modalMode === "signup" ? (
            <span className="mt-2 block text-[12px] text-mute">{t.auth.passwordHint}</span>
          ) : null}
        </label>
        <button
          type="submit"
          disabled={pending}
          className="touch inline-flex w-full items-center justify-center rounded-full bg-ink px-5 text-[16px] text-white disabled:opacity-40"
        >
          {modalMode === "signup" ? t.auth.submitCreate : t.auth.submitSignIn}
        </button>
      </form>

      {modalMode === "signin" ? (
        <button
          type="button"
          className="touch mt-4 w-full text-[14px] text-mute"
          onClick={() => setModalMode("reset")}
        >
          {t.auth.forgotPassword}
        </button>
      ) : null}
      <button
        type="button"
        className="touch mt-4 w-full text-[14px] text-mute"
        onClick={() => setModalMode(modalMode === "signup" ? "signin" : "signup")}
      >
        {modalMode === "signup" ? t.auth.switchToSignIn : t.auth.switchToCreate}
      </button>
    </Dialog>
  );
}
