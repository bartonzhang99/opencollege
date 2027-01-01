import type { ButtonHTMLAttributes } from "react";

const VARIANTS = {
  primary: "bg-ink text-white",
  secondary: "border border-line",
  outline: "border border-ink",
  unselected: "border border-line bg-white",
  text: "text-mute underline",
} as const;

const SIZES = {
  sm: "px-3 text-[13px]",
  md: "px-4 text-[14px]",
  lg: "px-5 text-[15px]",
} as const;

export type ButtonStyle = {
  readonly variant?: keyof typeof VARIANTS;
  readonly size?: keyof typeof SIZES;
  /** Layout only, such as margin or width. Add a variant or size for anything else. */
  readonly className?: string;
};

/** The button look, for links that act as buttons. */
export function buttonClass({ variant = "primary", size = "md", className = "" }: ButtonStyle = {}): string {
  const shape = variant === "text" ? "text-[13px]" : `rounded-full ${SIZES[size]}`;
  return `touch inline-flex items-center justify-center ${shape} ${VARIANTS[variant]} ${className}`.trim();
}

export function Button({
  variant,
  size,
  className = "",
  type = "button",
  ...props
}: ButtonStyle & Omit<ButtonHTMLAttributes<HTMLButtonElement>, "className">) {
  return (
    <button
      {...props}
      type={type}
      className={buttonClass({
        ...(variant ? { variant } : {}),
        ...(size ? { size } : {}),
        className: `disabled:opacity-60 ${className}`,
      })}
    />
  );
}
