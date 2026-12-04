"use client";

import React from "react";
import { ClayButton } from "./ClayButton";

export function EmergencyPanel({ onConnectDesk }: { onConnectDesk?: () => void }) {
  return (
    <div
      role="alert"
      style={{ "--fill": "var(--clay-rose)" } as React.CSSProperties}
      className="fixed inset-0 z-50 bg-[var(--clay-rose)] text-[var(--ink)] flex items-center justify-center p-6"
    >
      <div className="max-w-xl w-full space-y-6 text-center">
        <h1
          className="text-4xl font-semibold"
          style={{ fontFamily: "var(--font-display), sans-serif" }}
        >
          This sounds like an emergency.
        </h1>
        <p className="text-xl font-semibold">
          Come to the Emergency entrance, Gate 2
        </p>
        <div className="flex flex-wrap justify-center gap-4">
          <a
            href="tel:112"
            className="clay-control clay-focus min-h-[64px] px-8 flex items-center justify-center text-xl font-semibold"
            style={{ "--fill": "var(--clay-butter)" } as React.CSSProperties}
          >
            Call 112
          </a>
          <a
            href="tel:108"
            className="clay-control clay-focus min-h-[64px] px-8 flex items-center justify-center text-xl font-semibold"
            style={{ "--fill": "var(--clay-butter)" } as React.CSSProperties}
          >
            Call 108
          </a>
        </div>
        {onConnectDesk ? (
          <div className="pt-2">
            <ClayButton variant="primary" size="lg" onClick={onConnectDesk}>
              Connect me to the emergency desk
            </ClayButton>
          </div>
        ) : null}
        <p className="text-sm font-medium">The assistant has paused bookings.</p>
      </div>
    </div>
  );
}
