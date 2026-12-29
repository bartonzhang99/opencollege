import { useId, type ReactNode } from "react";

type ControlProps = {
  readonly id: string;
  readonly className: string;
  readonly "aria-invalid": boolean;
  readonly "aria-describedby": string | undefined;
};

/** A labelled form control. Pass the given props to one input or select. */
export function Field({
  label,
  hint,
  error,
  className,
  children,
}: {
  readonly label: ReactNode;
  readonly hint?: string;
  readonly error?: string | undefined;
  /** Layout only, such as margin or width. */
  readonly className?: string;
  readonly children: (control: ControlProps) => ReactNode;
}) {
  const id = useId();
  const noteId = `${id}-note`;
  const note = error ?? hint;
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-2 block text-[13px] text-mute">
        {label}
      </label>
      {children({
        id,
        className: "field",
        "aria-invalid": error !== undefined,
        "aria-describedby": note ? noteId : undefined,
      })}
      {note ? (
        <p id={noteId} className={error ? "mt-2 text-[13px]" : "mt-2 text-[12px] text-mute"}>
          {note}
        </p>
      ) : null}
    </div>
  );
}
