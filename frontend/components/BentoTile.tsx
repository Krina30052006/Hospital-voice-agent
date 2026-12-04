import React from "react";

export type TileSize = "S" | "M" | "L" | "XL" | "Wide" | "Tall";
export type TileFill = "sky" | "mint" | "lilac" | "butter" | "peach" | "rose";

const SIZE_CLASSES: Record<TileSize, string> = {
  S: "md:col-span-4 xl:col-span-3 xl:row-span-2",
  M: "md:col-span-4 xl:col-span-4 xl:row-span-2",
  L: "md:col-span-8 xl:col-span-6 xl:row-span-3",
  XL: "md:col-span-8 xl:col-span-8 xl:row-span-4",
  Wide: "md:col-span-8 xl:col-span-12 xl:row-span-2",
  Tall: "md:col-span-4 xl:col-span-3 xl:row-span-4",
};

const FILL_VARS: Record<TileFill, string> = {
  sky: "var(--clay-sky)",
  mint: "var(--clay-mint)",
  lilac: "var(--clay-lilac)",
  butter: "var(--clay-butter)",
  peach: "var(--clay-peach)",
  rose: "var(--clay-rose)",
};

export function BentoTile({
  title,
  size = "S",
  fill = "sky",
  footer,
  role,
  children,
  className = "",
}: {
  title: string;
  size?: TileSize;
  fill?: TileFill;
  footer?: string;
  role?: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section
      role={role}
      style={{ "--fill": FILL_VARS[fill] } as React.CSSProperties}
      className={`clay p-6 flex flex-col justify-between text-[var(--ink)] ${SIZE_CLASSES[size]} ${className}`}
    >
      <div>
        <h2
          className="text-base font-semibold text-[var(--ink-soft)] mb-3"
          style={{ fontFamily: "var(--font-display), sans-serif" }}
        >
          {title}
        </h2>
        <div>{children}</div>
      </div>
      {footer ? (
        <p className="text-xs text-[var(--ink-soft)] mt-4">{footer}</p>
      ) : null}
    </section>
  );
}
