import { createClient } from "@opencollege/api-client";

export function apiBaseUrl(): string {
  const publicUrl = process.env.NEXT_PUBLIC_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL;
  if (publicUrl) {
    return publicUrl.replace(/\/$/, "");
  }
  if (typeof window === "undefined") {
    return "http://127.0.0.1:8000";
  }
  return "/backend";
}

export function api() {
  return createClient(apiBaseUrl());
}
