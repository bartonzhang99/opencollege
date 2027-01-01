/** A message about something that failed, announced to screen readers. Shows nothing without text. */
export function ErrorText({
  children,
  className = "",
}: {
  readonly children: string | null | undefined;
  /** Layout only, such as margin. */
  readonly className?: string;
}) {
  return children ? (
    <p role="alert" className={`text-[14px] leading-6 ${className}`.trim()}>
      {children}
    </p>
  ) : null;
}
