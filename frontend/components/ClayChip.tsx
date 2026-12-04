import React from "react";

export function ClayChip({
  label,
  fill = "var(--clay-sky)",
  onClick,
}: {
  label: string;
  fill?: string;
  onClick?: () => void;
}) {
  const cls =
    "clay-control clay-focus inline-flex items-center px-4 py-2 text-sm font-medium text-[var(--ink)] rounded-full min-h-[40px]";
  if (onClick) {
    return (
      <button
        type="button"
        onClick={onClick}
        style={{ "--fill": fill, borderRadius: "var(--radius-pill)" } as React.CSSProperties}
        className={`${cls} cursor-pointer`}
      >
        {label}
      </button>
    );
  }
  return (
    <span
      style={{ "--fill": fill, borderRadius: "var(--radius-pill)" } as React.CSSProperties}
      className={cls}
    >
      {label}
    </span>
  );
}
