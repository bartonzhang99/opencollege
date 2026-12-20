const GIS_SRC = "https://accounts.google.com/gsi/client";

export type GoogleCredentialResponse = {
  readonly credential: string;
};

export type GoogleButtonOptions = {
  readonly type?: "standard" | "icon";
  readonly theme?: "outline" | "filled_blue" | "filled_black";
  readonly size?: "large" | "medium" | "small";
  readonly text?: "signin_with" | "signup_with" | "continue_with" | "signin";
  readonly shape?: "rectangular" | "pill" | "circle" | "square";
  readonly width?: number;
  readonly locale?: string;
};

export type GoogleAccountsId = {
  readonly initialize: (config: {
    readonly client_id: string;
    readonly callback: (response: unknown) => void;
  }) => void;
  readonly renderButton: (parent: HTMLElement, options: GoogleButtonOptions) => void;
};

export type GoogleIdentityServices = {
  readonly accounts: {
    readonly id: GoogleAccountsId;
  };
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isGoogleAccountsId(value: unknown): value is GoogleAccountsId {
  if (!isRecord(value)) {
    return false;
  }
  return typeof value.initialize === "function" && typeof value.renderButton === "function";
}

function isGoogleIdentityServices(value: unknown): value is GoogleIdentityServices {
  if (!isRecord(value) || !isRecord(value.accounts)) {
    return false;
  }
  return isGoogleAccountsId(value.accounts.id);
}

export function readGoogleIdentityServices(): GoogleIdentityServices | null {
  const candidate: unknown = Reflect.get(window, "google");
  return isGoogleIdentityServices(candidate) ? candidate : null;
}

export function parseGoogleCredential(response: unknown): GoogleCredentialResponse | null {
  if (!isRecord(response) || typeof response.credential !== "string") {
    return null;
  }
  const credential = response.credential.trim();
  if (!credential) {
    return null;
  }
  return { credential };
}

export function googleButtonLocale(locale: "en" | "zh-Hans"): string {
  return locale === "zh-Hans" ? "zh_CN" : "en";
}

export function loadGoogleIdentityServices(): Promise<GoogleIdentityServices> {
  const existing = readGoogleIdentityServices();
  if (existing) {
    return Promise.resolve(existing);
  }

  return new Promise((resolve, reject) => {
    const finish = () => {
      const loaded = readGoogleIdentityServices();
      if (loaded) {
        resolve(loaded);
        return;
      }
      reject(new Error("Google Identity Services failed to load"));
    };

    const current = document.querySelector(`script[src="${GIS_SRC}"]`);
    if (current instanceof HTMLScriptElement) {
      if (readGoogleIdentityServices()) {
        finish();
        return;
      }
      current.addEventListener("load", finish, { once: true });
      current.addEventListener(
        "error",
        () => reject(new Error("Google Identity Services failed to load")),
        { once: true },
      );
      return;
    }

    const script = document.createElement("script");
    script.src = GIS_SRC;
    script.async = true;
    script.defer = true;
    script.addEventListener("load", finish, { once: true });
    script.addEventListener(
      "error",
      () => reject(new Error("Google Identity Services failed to load")),
      { once: true },
    );
    document.head.appendChild(script);
  });
}
