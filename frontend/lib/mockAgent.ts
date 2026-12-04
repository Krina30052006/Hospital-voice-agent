import { AgentEvent } from "./events";

export type MockScenario =
  | "booking_success"
  | "slot_taken"
  | "reschedule"
  | "human_unavailable"
  | "api_timeout"
  | "emergency"
  | "verification_lockout"
  | "kb_miss"
  | "medical_advice_refusal";

export const MOCK_SCENARIOS: Record<MockScenario, AgentEvent[]> = {
  booking_success: [
    { type: "state", state: "COLLECT", intent: "book" },
    {
      type: "options",
      kind: "slots",
      items: [
        { slot_id: "s1", doctor: "Dr. Sneha", department: "Cardiology", start: "2026-12-06T10:00:00+05:30" },
        { slot_id: "s2", doctor: "Dr. Sneha", department: "Cardiology", start: "2026-12-06T10:30:00+05:30" },
      ],
    },
    {
      type: "confirm_request",
      action: "book",
      readback: { doctor: "Dr. Sneha", department: "Cardiology", start: "2026-12-06T10:00:00+05:30" },
      confirm_id: "c1",
    },
    {
      type: "result",
      action: "book",
      success: true,
      readback_verified: true,
      appointment: { id: "appt_101", doctor: "Dr. Sneha", department: "Cardiology", start: "2026-12-06T10:00:00+05:30" },
    },
  ],
  slot_taken: [
    { type: "state", state: "RESULT", intent: "book" },
    { type: "result", action: "book", success: false, readback_verified: false, error_code: "SLOT_UNAVAILABLE" },
  ],
  reschedule: [
    { type: "verification", verified: true, attempts: 1, max: 3 },
    {
      type: "result",
      action: "reschedule",
      success: true,
      readback_verified: true,
      appointment: { id: "appt_101", doctor: "Dr. Sneha", department: "Cardiology", start: "2026-12-07T11:00:00+05:30" },
    },
  ],
  human_unavailable: [
    { type: "state", state: "HANDOFF" },
    { type: "handoff", status: "unavailable", summary: "Caller requested reception callback." },
  ],
  api_timeout: [
    { type: "state", state: "RESULT" },
    { type: "result", action: "book", success: false, readback_verified: false, error_code: "TIMEOUT" },
  ],
  emergency: [
    { type: "state", state: "EMERGENCY" },
    { type: "emergency", script_id: "emergency_en" },
  ],
  verification_lockout: [{ type: "verification", verified: false, attempts: 3, max: 3 }],
  kb_miss: [{ type: "kb_miss" }],
  medical_advice_refusal: [{ type: "scope_refusal", reason: "medical_advice" }],
};
