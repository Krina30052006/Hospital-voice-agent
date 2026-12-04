export type AgentState =
  | "GREETING"
  | "INTENT"
  | "COLLECT"
  | "VERIFY"
  | "CONFIRM"
  | "EXECUTE"
  | "RESULT"
  | "CLOSE"
  | "HANDOFF"
  | "EMERGENCY";

export interface SlotOption {
  slot_id: string;
  doctor: string;
  department: string;
  start: string;
}

export type AgentEvent =
  | { type: "state"; state: AgentState; intent?: string }
  | { type: "verification"; verified: boolean; attempts: number; max: number }
  | { type: "options"; kind: "slots"; items: SlotOption[] }
  | {
      type: "confirm_request";
      action: "book" | "reschedule" | "cancel";
      readback: { doctor: string; department: string; start: string };
      confirm_id: string;
    }
  | {
      type: "result";
      action: "book" | "reschedule" | "cancel";
      success: boolean;
      readback_verified: boolean;
      appointment?: { id: string; doctor: string; department: string; start: string };
      error_code?: string;
    }
  | { type: "handoff"; status: "connecting" | "unavailable" | "connected"; summary: string }
  | { type: "emergency"; script_id: string }
  | { type: "kb_miss" }
  | { type: "scope_refusal"; reason: "medical_advice" | "out_of_scope" }
  | { type: "sms"; status: "offered" | "sent" };

export type UserAction = {
  type: "user_action";
  action: "confirm" | "decline" | "choose_slot" | "request_human" | "mute";
  payload?: Record<string, unknown>;
};

const KNOWN_TYPES = new Set([
  "state",
  "verification",
  "options",
  "confirm_request",
  "result",
  "handoff",
  "emergency",
  "kb_miss",
  "scope_refusal",
  "sms",
]);

export function parseAgentEvent(raw: unknown): AgentEvent | null {
  if (!raw || typeof raw !== "object") return null;
  const ev = raw as Record<string, unknown>;
  if (typeof ev.type !== "string" || !KNOWN_TYPES.has(ev.type)) {
    console.warn("[events] Ignoring unknown agent event:", ev.type);
    return null;
  }
  if (ev.type === "options" && Array.isArray(ev.items) && ev.items.length > 3) {
    console.warn("[events] Contract violation: options.items > 3, truncating to 3");
    return { ...(ev as AgentEvent & { type: "options" }), items: ev.items.slice(0, 3) };
  }
  return ev as AgentEvent;
}

export function isVerifiedSuccess(ev: Extract<AgentEvent, { type: "result" }>): boolean {
  return ev.success === true && ev.readback_verified === true;
}
