import React from "react";

export type ButtonVariant = "primary" | "success" | "caution" | "danger";

const VARIANT_FILL: Record<ButtonVariant, string> = {
  primary: "var(--clay-sky)",
  success: "var(--clay-mint)",
  caution: "var(--clay-peach)",
  danger: "var(--clay-rose)",
};

export function ClayButton({
  variant = "primary",
  size = "md",
  pressed = false,
  className = "",
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  size?: "md" | "lg";
  pressed?: boolean;
}) {
  const sizeCls = size === "lg" ? "min-h-[64px] px-6 text-lg" : "min-h-[48px] px-5 text-base";
  return (
    <button
      {...props}
      style={{ "--fill": VARIANT_FILL[variant], ...(props.style || {}) } as React.CSSProperties}
      className={`clay-control clay-focus font-semibold text-[var(--ink)] inline-flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed ${sizeCls} ${
        pressed ? "clay-pressed" : ""
      } ${className}`}
    >
      {children}
    </button>
  );
}
