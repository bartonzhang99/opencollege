/** A page title with the readiness percentage beside it. */
export function ReadinessHeading({ title, percent }: { readonly title: string; readonly percent: number }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-3">
      <h1 className="page-title">{title}</h1>
      <p className="text-[40px] font-semibold leading-none tracking-tight">
        {Math.round(percent)}
        <span className="text-[20px] text-mute">%</span>
      </p>
    </div>
  );
}
