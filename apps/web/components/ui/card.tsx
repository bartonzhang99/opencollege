import type { ReactNode } from "react";

const PADDING = {
  none: "",
  compact: "px-4 py-4 sm:px-5",
  normal: "p-5",
  large: "p-5 md:p-6",
} as const;

export type CardStyle = {
  readonly padding?: keyof typeof PADDING;
  readonly highlighted?: boolean;
  /** Layout only, such as margin or width. */
  readonly className?: string;
};

/** The card look, for links and buttons that are cards. */
export function cardClass({ padding = "normal", highlighted = false, className = "" }: CardStyle = {}): string {
  const border = highlighted ? "border-ink" : "border-line";
  return `rounded-3xl border bg-white ${border} ${PADDING[padding]} ${className}`.trim();
}

export function Card({
  as: Element = "div",
  children,
  ...style
}: CardStyle & {
  readonly as?: "div" | "article" | "section" | "li";
  readonly children: ReactNode;
}) {
  return <Element className={cardClass(style)}>{children}</Element>;
}
