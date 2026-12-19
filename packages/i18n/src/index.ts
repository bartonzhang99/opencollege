import type { Locale } from "@opencollege/shared";
import { en, type Messages } from "./en";
import { zhHans } from "./zh-Hans";

export type { Messages };
export { en, zhHans };

export const catalogs: Record<Locale, Messages> = {
  en,
  "zh-Hans": zhHans,
};

export function messagesFor(locale: Locale): Messages {
  return catalogs[locale];
}

export function isLocale(value: string): value is Locale {
  return value === "en" || value === "zh-Hans";
}
