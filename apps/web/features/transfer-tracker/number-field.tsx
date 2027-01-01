"use client";

import { useState } from "react";
import { Field } from "@/components/ui/field";

/** A number input that keeps what is being typed, such as "3.", and reports a value in range. */
export function NumberField({
  label,
  value,
  max,
  step,
  className = "",
  onChange,
}: {
  readonly label: string;
  readonly value: number;
  readonly max: number;
  readonly step: number;
  /** Layout only, such as width. */
  readonly className?: string;
  readonly onChange: (value: number) => void;
}) {
  const [draft, setDraft] = useState<string | null>(null);

  const type = (text: string) => {
    const typed = Number(text);
    if (text.trim() === "" || !Number.isFinite(typed)) {
      setDraft(text);
      return;
    }
    const inRange = Math.min(max, Math.max(0, typed));
    setDraft(inRange === typed ? text : String(inRange));
    onChange(inRange);
  };

  const finish = () => {
    // Every other draft was reported while it was typed.
    if (draft?.trim() === "") {
      onChange(0);
    }
    setDraft(null);
  };

  return (
    <Field label={label} className={className}>
      {(control) => (
        <input
          {...control}
          type="number"
          min={0}
          max={max}
          step={step}
          inputMode="decimal"
          value={draft ?? String(value)}
          onChange={(event) => type(event.target.value)}
          onBlur={finish}
        />
      )}
    </Field>
  );
}
