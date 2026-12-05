"use client";

import { useCallback, useEffect, useState } from "react";
import { MOCK_SCENARIOS, MockScenario } from "@/lib/mockAgent";

export function useMockAgent(
  dispatchEvent: (raw: unknown) => void,
  resetSession: () => void,
) {
  const [scenario, setScenario] = useState<MockScenario>("booking_success");
  const [isMock, setIsMock] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const urlMock = params.get("mock") as MockScenario | null;
    const envMock = process.env.NEXT_PUBLIC_USE_MOCK === "true";
    if (urlMock && urlMock in MOCK_SCENARIOS) {
      setScenario(urlMock);
      setIsMock(true);
    } else if (envMock) {
      setIsMock(true);
    }
  }, []);

  const events = MOCK_SCENARIOS[scenario] ?? [];

  const restart = useCallback(() => {
    resetSession();
    setStepIndex(0);
  }, [resetSession]);

  const stepNext = useCallback(() => {
    if (stepIndex < events.length) {
      dispatchEvent(events[stepIndex]);
      setStepIndex((i) => i + 1);
    }
  }, [dispatchEvent, events, stepIndex]);

  useEffect(() => {
    if (!isMock || stepIndex >= events.length) return;
    const timer = setTimeout(() => {
      dispatchEvent(events[stepIndex]);
      setStepIndex((i) => i + 1);
    }, 600);
    return () => clearTimeout(timer);
  }, [isMock, stepIndex, events, dispatchEvent]);

  return {
    isMock,
    scenario,
    setScenario: (next: MockScenario) => {
      resetSession();
      setScenario(next);
      setStepIndex(0);
    },
    restart,
    stepNext,
    isDone: stepIndex >= events.length,
  };
}
