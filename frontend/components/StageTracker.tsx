import React from "react";
import { AgentState } from "@/lib/events";

const LABELS: Record<AgentState, string> = {
  GREETING: "Connecting",
  INTENT: "Listening",
  COLLECT: "Collecting details",
  VERIFY: "Verifying you",
  CONFIRM: "Needs your yes",
  EXECUTE: "Working on it",
  RESULT: "Result",
  CLOSE: "Call ending",
  HANDOFF: "Connecting to staff",
  EMERGENCY: "Emergency",
};

const MAIN_STAGES: AgentState[] = [
  "GREETING",
  "INTENT",
  "COLLECT",
  "VERIFY",
  "CONFIRM",
  "EXECUTE",
  "RESULT",
  "CLOSE",
];

export function StageTracker({ state }: { state: AgentState }) {
  const activeIdx = MAIN_STAGES.indexOf(state);
  return (
    <div className="space-y-2">
      <p className="text-lg font-semibold text-[var(--ink)]">{LABELS[state]}</p>
      <div className="flex items-center gap-1.5" aria-label={`Stage: ${LABELS[state]}`}>
        {MAIN_STAGES.map((s, idx) => (
          <span
            key={s}
            className={`h-2.5 w-2.5 rounded-full ${
              idx <= activeIdx ? "bg-[var(--ink)]" : "bg-[var(--ink-soft)]/30"
            }`}
          />
        ))}
      </div>
    </div>
  );
}
