"use client";

import type { Locale } from "@opencollege/shared";
import { useEffect, useRef, useState } from "react";
import {
  googleButtonLocale,
  loadGoogleIdentityServices,
  parseGoogleCredential,
} from "@/features/auth/google-identity";

type GoogleSignInButtonProps = {
  readonly clientId: string;
  readonly locale: Locale;
  readonly label: string;
  readonly disabled: boolean;
  readonly onCredential: (idToken: string) => void;
  readonly onError: () => void;
};

let initializedClientId: string | null = null;

function GoogleMark() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5">
      <path
        fill="#4285F4"
        d="M23.49 12.27c0-.82-.07-1.64-.23-2.43H12v4.6h6.46a5.52 5.52 0 0 1-2.4 3.63v3h3.88c2.27-2.09 3.55-5.17 3.55-8.8Z"
      />
      <path
        fill="#34A853"
        d="M12 24c3.24 0 5.97-1.07 7.96-2.93l-3.88-3c-1.08.74-2.47 1.16-4.08 1.16-3.13 0-5.79-2.11-6.74-4.96H1.27v3.09A12 12 0 0 0 12 24Z"
      />
      <path
        fill="#FBBC05"
        d="M5.26 14.27A7.2 7.2 0 0 1 4.88 12c0-.79.14-1.55.38-2.27V6.64H1.27A12 12 0 0 0 0 12c0 1.94.46 3.77 1.27 5.36l3.99-3.09Z"
      />
      <path
        fill="#EA4335"
        d="M12 4.75c1.76 0 3.34.6 4.59 1.79l3.44-3.44C17.96 1.14 15.24 0 12 0 7.31 0 3.26 2.69 1.27 6.64l3.99 3.09C6.21 6.86 8.87 4.75 12 4.75Z"
      />
    </svg>
  );
}

export function GoogleSignInButton({
  clientId,
  locale,
  label,
  disabled,
  onCredential,
  onError,
}: GoogleSignInButtonProps) {
  const gisHostRef = useRef<HTMLDivElement | null>(null);
  const onCredentialRef = useRef(onCredential);
  const onErrorRef = useRef(onError);
  const [ready, setReady] = useState(false);
  onCredentialRef.current = onCredential;
  onErrorRef.current = onError;

  useEffect(() => {
    const host = gisHostRef.current;
    if (!host) {
      return;
    }
    let cancelled = false;
    setReady(false);
    host.replaceChildren();

    void loadGoogleIdentityServices()
      .then((google) => {
        if (cancelled || !gisHostRef.current) {
          return;
        }
        if (initializedClientId !== clientId) {
          google.accounts.id.initialize({
            client_id: clientId,
            callback: (response: unknown) => {
              const parsed = parseGoogleCredential(response);
              if (!parsed) {
                onErrorRef.current();
                return;
              }
              onCredentialRef.current(parsed.credential);
            },
          });
          initializedClientId = clientId;
        }
        google.accounts.id.renderButton(gisHostRef.current, {
          type: "standard",
          theme: "outline",
          size: "large",
          text: "continue_with",
          shape: "pill",
          width: 320,
          locale: googleButtonLocale(locale),
        });
        setReady(true);
      })
      .catch(() => {
        if (!cancelled) {
          onErrorRef.current();
        }
      });

    return () => {
      cancelled = true;
      host.replaceChildren();
    };
  }, [clientId, locale]);

  const openGoogle = () => {
    const googleButton = gisHostRef.current?.querySelector("div[role='button']");
    if (googleButton instanceof HTMLElement) {
      googleButton.click();
      return;
    }
    onError();
  };

  return (
    <div className="relative">
      <div
        ref={gisHostRef}
        className="pointer-events-none absolute h-0 w-0 overflow-hidden opacity-0"
        aria-hidden="true"
      />
      <button
        type="button"
        disabled={disabled || !ready}
        onClick={openGoogle}
        className="touch inline-flex w-full items-center justify-center gap-3 rounded-full border border-line bg-white px-5 text-[16px] text-ink disabled:opacity-40"
      >
        <GoogleMark />
        <span>{label}</span>
      </button>
    </div>
  );
}
