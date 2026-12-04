import React from "react";

export function Toast({
  message,
  type = "info",
}: {
  message: string;
  type?: "info" | "error";
}) {
  const fill = type === "error" ? "var(--clay-rose)" : "var(--clay-butter)";
  return (
    <div
      role={type === "error" ? "alert" : "status"}
      style={{ "--fill": fill } as React.CSSProperties}
      className="clay-control px-5 py-3 text-sm font-medium text-[var(--ink)]"
    >
      {message}
    </div>
  );
}
