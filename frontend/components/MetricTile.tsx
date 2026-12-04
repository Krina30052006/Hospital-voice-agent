import React from "react";
import { BentoTile, TileFill, TileSize } from "./BentoTile";

export function MetricTile({
  title,
  value,
  subtitle,
  status = "ok",
  size = "S",
  large = false,
}: {
  title: string;
  value: string | number;
  subtitle?: string;
  status?: "ok" | "warn" | "breach" | "neutral";
  size?: TileSize;
  large?: boolean;
}) {
  const fillMap: Record<string, TileFill> = {
    ok: "mint",
    warn: "butter",
    breach: "rose",
    neutral: "sky",
  };

  return (
    <BentoTile title={title} size={size} fill={fillMap[status]} footer={subtitle}>
      <div
        className={`${large ? "text-5xl" : "text-3xl"} font-semibold text-[var(--ink)]`}
        style={{ fontFamily: "var(--font-display), sans-serif" }}
      >
        {value}
      </div>
    </BentoTile>
  );
}
