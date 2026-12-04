"use client";

import React from "react";
import { CallSessionState } from "@/lib/CallSessionProvider";
import { COPY } from "@/lib/copy";
import { ConfirmSheet } from "./ConfirmSheet";
import { ResultCard } from "./ResultCard";
import { SlotCard } from "./SlotCard";

export function ActionCard({
  session,
  onSelectSlot,
  onConfirm,
  onDecline,
  onTalkToHuman,
}: {
  session: CallSessionState;
  onSelectSlot?: (slotId: string) => void;
  onConfirm?: () => void;
  onDecline?: () => void;
  onTalkToHuman?: () => void;
}) {
  if (session.lastResult) {
    return (
      <ResultCard
        result={session.lastResult}
        onTalkToHuman={onTalkToHuman}
      />
    );
  }

  if (session.confirmRequest) {
    return (
      <ConfirmSheet
        action={session.confirmRequest.action}
        readback={session.confirmRequest.readback}
        onConfirm={() => onConfirm?.()}
        onDecline={() => onDecline?.()}
      />
    );
  }

  if (session.options.length > 0) {
    return (
      <div className="space-y-2.5">
        {session.options.slice(0, 3).map((slot) => (
          <SlotCard key={slot.slot_id} slot={slot} onSelect={onSelectSlot} />
        ))}
      </div>
    );
  }

  if (session.handoff) {
    return (
      <div className="clay-control p-4 space-y-2" style={{ "--fill": "var(--clay-peach)" } as React.CSSProperties}>
        <p className="font-semibold">
          {session.handoff.status === "unavailable"
            ? "No staff member is available right now."
            : "Connecting you to our staff."}
        </p>
        <p className="text-sm text-[var(--ink-soft)]">{session.handoff.summary}</p>
      </div>
    );
  }

  if (session.attempts >= session.maxAttempts && !session.verified) {
    return (
      <div className="clay-control p-4" style={{ "--fill": "var(--clay-peach)" } as React.CSSProperties}>
        <p className="font-semibold">
          We couldn&apos;t verify you after {session.maxAttempts} tries. A staff member will help.
        </p>
      </div>
    );
  }

  if (session.scopeRefusal === "medical_advice") {
    return (
      <p className="text-base text-[var(--ink)]">
        I can&apos;t give medical advice. I can book an appointment or point you to the emergency desk.
      </p>
    );
  }

  if (session.kbMiss) {
    return (
      <p className="text-base text-[var(--ink)]">
        I don&apos;t have that information. I can connect you to our staff.
      </p>
    );
  }

  return <p className="text-base text-[var(--ink-soft)]">{COPY.idlePrompt}</p>;
}
