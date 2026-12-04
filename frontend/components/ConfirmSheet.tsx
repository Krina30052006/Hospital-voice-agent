"use client";

import React from "react";
import { ClayButton } from "./ClayButton";
import { COPY } from "@/lib/copy";

export function ConfirmSheet({
  action,
  readback,
  onConfirm,
  onDecline,
}: {
  action: "book" | "reschedule" | "cancel";
  readback: { doctor: string; department: string; start: string };
  onConfirm: () => void;
  onDecline: () => void;
}) {
  return (
    <div className="space-y-4">
      <p className="text-base font-semibold text-[var(--ink)]">
        Please confirm to {action}:
      </p>
      <div className="clay-control p-4 space-y-1 text-sm" style={{ "--fill": "var(--clay-butter)" } as React.CSSProperties}>
        <div><strong>Doctor:</strong> {readback.doctor}</div>
        <div><strong>Department:</strong> {readback.department}</div>
        <div><strong>Time:</strong> {readback.start}</div>
      </div>
      <div className="flex flex-wrap gap-3">
        <ClayButton variant="success" onClick={onConfirm}>
          {COPY.confirmBook}
        </ClayButton>
        <ClayButton variant="caution" onClick={onDecline}>
          {COPY.changeOption}
        </ClayButton>
      </div>
    </div>
  );
}
