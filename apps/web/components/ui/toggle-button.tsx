import type { ReactNode } from "react";
import { buttonClass, type ButtonStyle } from "./button";

/** A button that stays filled in while its choice is on. */
export function ToggleButton({
  pressed,
  onClick,
  size = "md",
  children,
}: {
  readonly pressed: boolean;
  readonly onClick: () => void;
  readonly size?: NonNullable<ButtonStyle["size"]>;
  readonly children: ReactNode;
}) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={buttonClass({
        variant: pressed ? "primary" : "secondary",
        size,
        className: pressed ? "shrink-0" : "shrink-0 bg-white",
      })}
    >
      {children}
    </button>
  );
}
