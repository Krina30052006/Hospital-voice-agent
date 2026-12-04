import { describe, expect, it } from "vitest";
import { isVerifiedSuccess, parseAgentEvent } from "../lib/events";

describe("parseAgentEvent", () => {
  it("ignores unknown events", () => {
    expect(parseAgentEvent({ type: "unknown_future_event" })).toBeNull();
  });

  it("truncates options to 3", () => {
    const parsed = parseAgentEvent({
      type: "options",
      kind: "slots",
      items: [
        { slot_id: "1", doctor: "A", department: "D", start: "t1" },
        { slot_id: "2", doctor: "A", department: "D", start: "t2" },
        { slot_id: "3", doctor: "A", department: "D", start: "t3" },
        { slot_id: "4", doctor: "A", department: "D", start: "t4" },
      ],
    });
    expect(parsed?.type).toBe("options");
    if (parsed?.type === "options") {
      expect(parsed.items).toHaveLength(3);
    }
  });

  it("treats result as success only when readback_verified is true", () => {
    expect(
      isVerifiedSuccess({
        type: "result",
        action: "book",
        success: true,
        readback_verified: false,
      })
    ).toBe(false);

    expect(
      isVerifiedSuccess({
        type: "result",
        action: "book",
        success: true,
        readback_verified: true,
      })
    ).toBe(true);
  });
});
