import { parseStudentProfile, type StudentProfile } from "@opencollege/shared";

const KEY = "opencollege.profile";

export function saveProfile(profile: StudentProfile): void {
  window.localStorage.setItem(KEY, JSON.stringify(profile));
}

export function loadProfile(): StudentProfile | null {
  const raw = window.localStorage.getItem(KEY);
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
