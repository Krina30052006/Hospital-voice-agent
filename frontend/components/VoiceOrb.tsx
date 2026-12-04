"use client";

import React from "react";
import { AgentState } from "@/lib/events";

export function VoiceOrb({
  state,
  audioLevel = 0,
  isSpeaking = false,
}: {
  state: AgentState;
  audioLevel?: number;
  isSpeaking?: boolean;
}) {
  let fill = "var(--clay-sky)";
  let label = "Ready";
  if (state === "EMERGENCY") {
    fill = "var(--clay-rose)";
    label = "Emergency";
  } else if (state === "EXECUTE") {
    fill = "var(--clay-butter)";
    label = "Working on it...";
  } else if (isSpeaking) {
    fill = "var(--clay-lilac)";
    label = "Speaking...";
  } else if (state === "INTENT" || state === "COLLECT") {
    fill = "var(--clay-mint)";
    label = "Listening...";
  }

  const scale = 1 + Math.min(0.06, audioLevel * 0.06);

  return (
    <div className="flex flex-col items-center justify-center py-4 gap-4">
      <div
        aria-label={label}
        style={
          {
            "--fill": fill,
            transform: `scale(${scale})`,
            transition: "transform 160ms ease",
          } as React.CSSProperties
        }
        className="clay w-36 h-36 rounded-full flex items-center justify-center"
      >
        <span className="text-sm font-semibold text-[var(--ink)]">{label}</span>
      </div>
    </div>
  );
}
