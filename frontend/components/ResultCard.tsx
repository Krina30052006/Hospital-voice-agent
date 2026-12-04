"use client";

import React from "react";
import { AgentEvent, isVerifiedSuccess } from "@/lib/events";
import { COPY } from "@/lib/copy";
import { ClayButton } from "./ClayButton";

export function ResultCard({
  result,
  onSeeOtherTimes,
  onTalkToHuman,
}: {
  result: Extract<AgentEvent, { type: "result" }>;
  onSeeOtherTimes?: () => void;
  onTalkToHuman?: () => void;
}) {
  if (isVerifiedSuccess(result) && result.appointment) {
    return (
      <div
        style={{ "--fill": "var(--clay-mint)" } as React.CSSProperties}
        className="clay-control p-5 space-y-2"
      >
        <p className="text-lg font-semibold text-[var(--ink)]">
          Appointment {result.action === "cancel" ? "cancelled" : result.action === "reschedule" ? "rescheduled" : "booked"}
        </p>
        <p className="text-sm text-[var(--ink)]">
          <strong>ID:</strong> {result.appointment.id}
        </p>
        <p className="text-sm text-[var(--ink-soft)]">
          {result.appointment.doctor} · {result.appointment.department} · {result.appointment.start}
        </p>
      </div>
    );
  }

  const reason =
    result.error_code === "SLOT_UNAVAILABLE"
      ? "The slot was just taken."
      : result.error_code === "TIMEOUT"
      ? "The system did not respond in time."
      : "We could not confirm this action.";

  return (
    <div
      role="alert"
      style={{ "--fill": "var(--clay-rose)" } as React.CSSProperties}
      className="clay-control p-5 space-y-3"
    >
      <p className="text-lg font-semibold text-[var(--ink)]">{COPY.notConfirmedTitle}</p>
      <p className="text-sm text-[var(--ink)]">{reason}</p>
      <div className="flex flex-wrap gap-2">
        <ClayButton variant="primary" onClick={onSeeOtherTimes}>
          {COPY.seeOtherTimes}
        </ClayButton>
        <ClayButton variant="caution" onClick={onTalkToHuman}>
          {COPY.talkToHuman}
        </ClayButton>
      </div>
    </div>
  );
}
