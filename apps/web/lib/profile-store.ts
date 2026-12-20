import { parseStudentProfile, type StudentProfile } from "@opencollege/shared";

const PROFILE_KEY = "opencollege.profile";
const PROFILE_ID_KEY = "opencollege.profile_id";
const ANONYMOUS_ID_KEY = "opencollege.anonymous_id";

export function saveProfile(profile: StudentProfile): void {
  window.localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
}

export function loadProfile(): StudentProfile | null {
  const raw = window.localStorage.getItem(PROFILE_KEY);
  if (!raw) {
    return null;
  }
  try {
    const parsed: unknown = JSON.parse(raw);
    return parseStudentProfile(parsed);
  } catch {
    return null;
  }
}

export function saveProfileId(profileId: string): void {
  window.localStorage.setItem(PROFILE_ID_KEY, profileId);
}

export function loadProfileId(): string | null {
  return window.localStorage.getItem(PROFILE_ID_KEY);
}

export function clearProfileId(): void {
  window.localStorage.removeItem(PROFILE_ID_KEY);
}

export function clearProfile(): void {
  window.localStorage.removeItem(PROFILE_KEY);
  clearProfileId();
}

export function getAnonymousId(): string {
  const existing = window.localStorage.getItem(ANONYMOUS_ID_KEY);
  if (existing) {
    return existing;
  }
  const created = crypto.randomUUID();
  window.localStorage.setItem(ANONYMOUS_ID_KEY, created);
  return created;
}
