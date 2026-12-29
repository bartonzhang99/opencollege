export function ProgressMeter({
  value,
  label,
}: {
  readonly value: number;
  readonly label: string;
}) {
  const width = Math.max(0, Math.min(100, value));
  return (
    <div
      className="h-2 overflow-hidden rounded-full bg-[#ececf1]"
      role="progressbar"
      aria-valuenow={Math.round(width)}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label}
    >
      <div className="progress-fill" style={{ width: `${width}%` }} />
    </div>
  );
}
