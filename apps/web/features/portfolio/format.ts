import type { Locale } from "@opencollege/shared";

export function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_match, key: string) => {
    const value = values[key];
    return value === undefined ? "" : String(value);
  });
}

export function formatPortfolioDate(value: string | null, locale: Locale, emptyLabel: string): string {
  if (!value) {
    return emptyLabel;
  }
  const parsed = new Date(`${value}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat(locale === "zh-Hans" ? "zh-CN" : "en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(parsed);
}

export function nextPortfolioStatus(status: "todo" | "in_progress" | "done"): "todo" | "in_progress" | "done" {
  if (status === "todo") {
    return "in_progress";
  }
  if (status === "in_progress") {
    return "done";
  }
  return "todo";
}
