"use client";

import React, { createContext, useContext, useState } from "react";
import { AgentEvent, AgentState, parseAgentEvent, SlotOption } from "./events";

export interface CallSessionState {
  state: AgentState;
  intent?: string;
  verified: boolean;
  attempts: number;
  maxAttempts: number;
  options: SlotOption[];
  confirmRequest: Extract<AgentEvent, { type: "confirm_request" }> | null;
  lastResult: Extract<AgentEvent, { type: "result" }> | null;
  handoff: Extract<AgentEvent, { type: "handoff" }> | null;
  isEmergency: boolean;
  kbMiss: boolean;
  scopeRefusal: "medical_advice" | "out_of_scope" | null;
}

const INITIAL_STATE: CallSessionState = {
  state: "GREETING",
  verified: false,
  attempts: 0,
  maxAttempts: 3,
  options: [],
  confirmRequest: null,
  lastResult: null,
  handoff: null,
  isEmergency: false,
  kbMiss: false,
  scopeRefusal: null,
};

const CallSessionContext = createContext<{
  session: CallSessionState;
  dispatchEvent: (raw: unknown) => void;
  resetSession: () => void;
} | null>(null);

export function CallSessionProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<CallSessionState>(INITIAL_STATE);

  const dispatchEvent = (raw: unknown) => {
    const ev = parseAgentEvent(raw);
    if (!ev) return;

    setSession((prev) => {
      switch (ev.type) {
        case "state":
          return {
            ...prev,
            state: ev.state,
            intent: ev.intent ?? prev.intent,
            isEmergency: ev.state === "EMERGENCY" ? true : prev.isEmergency,
          };
        case "verification":
          return { ...prev, verified: ev.verified, attempts: ev.attempts, maxAttempts: ev.max };
        case "options":
          return { ...prev, options: ev.items, confirmRequest: null, lastResult: null };
        case "confirm_request":
          return { ...prev, confirmRequest: ev, lastResult: null };
        case "result":
          return { ...prev, lastResult: ev, confirmRequest: null };
        case "handoff":
          return { ...prev, handoff: ev };
        case "emergency":
          return { ...prev, isEmergency: true, state: "EMERGENCY" };
        case "kb_miss":
          return { ...prev, kbMiss: true };
        case "scope_refusal":
          return { ...prev, scopeRefusal: ev.reason };
        default:
          return prev;
      }
    });
  };

  const resetSession = () => setSession(INITIAL_STATE);

  return (
    <CallSessionContext.Provider value={{ session, dispatchEvent, resetSession }}>
      {children}
    </CallSessionContext.Provider>
  );
}

export function useCallSession() {
  const ctx = useContext(CallSessionContext);
  if (!ctx) throw new Error("useCallSession must be used inside CallSessionProvider");
  return ctx;
}
