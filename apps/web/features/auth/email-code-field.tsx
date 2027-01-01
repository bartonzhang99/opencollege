"use client";

import { useLanguage } from "@/features/language/language-provider";

export const EMAIL_CODE_LENGTH = 8;

export function EmailCodeField({
  value,
  onChange,
}: {
  readonly value: string;
  readonly onChange: (code: string) => void;
}) {
  const { t } = useLanguage();
  return (
    <label className="block">
      <span className="mb-2 block text-[13px] text-mute">{t.auth.code}</span>
      <input
        className="field"
        type="text"
        autoComplete="one-time-code"
        inputMode="numeric"
        value={value}
        // People paste codes with spaces, so clean the text instead of limiting its length.
        onChange={(event) => onChange(event.target.value.replace(/\D/g, "").slice(0, EMAIL_CODE_LENGTH))}
      />
    </label>
  );
}
