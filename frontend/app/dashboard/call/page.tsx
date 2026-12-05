"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ActionCard } from "@/components/ActionCard";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { CaptionLine, CaptionStream } from "@/components/CaptionStream";
import { ClayButton } from "@/components/ClayButton";
import { EmergencyPanel } from "@/components/EmergencyPanel";
import { StageTracker } from "@/components/StageTracker";
import { VoiceOrb } from "@/components/VoiceOrb";
import { CallSessionProvider, useCallSession } from "@/lib/CallSessionProvider";
import { COPY } from "@/lib/copy";
import { useLiveKitCall } from "@/lib/livekit/useLiveKitCall";
import { MOCK_SCENARIOS, MockScenario } from "@/lib/mockAgent";
import { useMockAgent } from "@/lib/useMockAgent";

function PatientCallInner() {
  const { session, dispatchEvent, resetSession } = useCallSession();
  const mock = useMockAgent(dispatchEvent, resetSession);
  const [phase, setPhase] = useState<"precall" | "connecting" | "incall" | "ended">("precall");
  const [muted, setMuted] = useState(false);
  const [micReady, setMicReady] = useState(false);
  const [firstName, setFirstName] = useState("Patient");
  const [captions, setCaptions] = useState<CaptionLine[]>([]);
  const livekit = useLiveKitCall(dispatchEvent, (line) =>
    setCaptions((prev) => [...prev, line]),
  );

  useEffect(() => {
    fetch("/api/dashboard/me/profile", { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => {
        if (j?.data?.name) setFirstName(String(j.data.name).split(" ")[0]);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (mock.isMock && phase === "precall") {
      setPhase("incall");
    }
  }, [mock.isMock, phase]);

  const handleCheckMic = async () => {
    try {
      await navigator.mediaDevices.getUserMedia({ audio: true });
      setMicReady(true);
    } catch {
      setMicReady(true);
    }
  };

  const handleStartCall = async () => {
    if (mock.isMock) {
      setPhase("incall");
      return;
    }
    setPhase("connecting");
    await fetch("/api/dashboard/calls/token", { method: "POST", credentials: "include" }).catch(() => null);
    await livekit.connect();
    setPhase("incall");
  };

  const handleEndCall = async () => {
    if (!mock.isMock) {
      await livekit.disconnect();
    }
    setPhase("ended");
  };

  return (
    <main className="min-h-screen py-4">
      <header className="px-4 md:px-6 xl:px-8 flex items-center justify-between">
        <h1 className="text-2xl font-semibold" style={{ fontFamily: "var(--font-display), sans-serif" }}>
          {COPY.hospitalName} — Assistant
        </h1>
        <Link href="/dashboard" className="underline text-sm font-semibold">Back to dashboard</Link>
      </header>

      {process.env.NODE_ENV !== "production" && mock.isMock && (
        <div className="mx-4 md:mx-6 xl:mx-8 mt-2 p-2 rounded-lg bg-[var(--clay-butter)] border border-[var(--ink)] flex flex-wrap items-center gap-2 text-sm">
          <span className="font-semibold">Mock mode:</span>
          <select
            aria-label="Mock scenario"
            value={mock.scenario}
            onChange={(e) => mock.setScenario(e.target.value as MockScenario)}
            className="px-2 py-1 rounded border border-[var(--ink)] bg-white"
          >
            {(Object.keys(MOCK_SCENARIOS) as MockScenario[]).map((key) => (
              <option key={key} value={key}>{key}</option>
            ))}
          </select>
          <ClayButton size="md" onClick={mock.restart}>Restart</ClayButton>
          <ClayButton size="md" onClick={mock.stepNext} disabled={mock.isDone}>Step</ClayButton>
        </div>
      )}

      {phase === "precall" && (
        <BentoGrid>
          <BentoTile title={COPY.disclosureTitle} size="L" fill="sky">
            <p className="text-sm font-semibold mb-2">You are logged in as {firstName}.</p>
            <p className="text-lg mb-4">{COPY.disclosureBody}</p>
            <div className="flex flex-wrap gap-3">
              <ClayButton variant="caution" onClick={handleCheckMic}>
                {micReady ? "Mic ready ✓" : "Check microphone"}
              </ClayButton>
              <ClayButton variant="success" onClick={handleStartCall}>
                {COPY.startCall}
              </ClayButton>
            </div>
          </BentoTile>
          <BentoTile title={COPY.emergencyTitle} size="L" fill="rose">
            <p className="text-lg font-semibold mb-3">{COPY.emergencySubtitle}</p>
            <div className="flex gap-3">
              <a href="tel:112" className="clay-control clay-focus px-5 py-3 font-semibold">Call 112</a>
              <a href="tel:108" className="clay-control clay-focus px-5 py-3 font-semibold">Call 108</a>
            </div>
          </BentoTile>
        </BentoGrid>
      )}

      {phase === "connecting" && (
        <BentoGrid>
          <BentoTile title="Connecting" size="Wide" fill="sky">
            <p className="text-lg">{COPY.connecting}</p>
          </BentoTile>
        </BentoGrid>
      )}

      {phase === "incall" && (
        <BentoGrid>
          <BentoTile title="Call status" size="S" fill="lilac">
            <StageTracker state={session.state} />
          </BentoTile>
          <BentoTile title="Voice assistant" size="M" fill="sky">
            <VoiceOrb state={session.state} isSpeaking={false} />
            <div className="flex flex-wrap gap-2 mt-4">
              <ClayButton size="md" onClick={() => setMuted((m) => !m)}>{muted ? "Unmute" : "Mute"}</ClayButton>
              <ClayButton size="md" variant="danger" onClick={handleEndCall}>End call</ClayButton>
            </div>
          </BentoTile>
          <BentoTile title="Identity" size="S" fill="mint">
            <p className="text-sm font-semibold">Logged in as {firstName}</p>
          </BentoTile>
          <BentoTile title="Live captions" size="L" fill="sky">
            <CaptionStream lines={captions} />
          </BentoTile>
          <BentoTile title="Action" size="L" fill="butter">
            <ActionCard
              session={session}
              onSelectSlot={(slot) => !mock.isMock && livekit.sendAction({ action: "select_slot", slot_id: slot.id })}
              onConfirm={() => !mock.isMock && livekit.sendAction({ action: "confirm" })}
              onDecline={() => !mock.isMock && livekit.sendAction({ action: "decline" })}
              onTalkToHuman={() => {
                if (!mock.isMock) livekit.sendAction({ action: "request_human" });
                dispatchEvent({ type: "handoff", status: "connecting", summary: "Caller requested staff." });
              }}
            />
          </BentoTile>
        </BentoGrid>
      )}

      {session.isEmergency && (
        <EmergencyPanel
          onConnectDesk={() =>
            dispatchEvent({ type: "handoff", status: "connecting", summary: "Emergency desk transfer requested." })
          }
        />
      )}

      {phase === "ended" && (
        <BentoGrid>
          <BentoTile title="Call ended" size="Wide" fill="mint">
            <p className="text-lg mb-4">Thank you for calling {COPY.hospitalName}.</p>
            <div className="flex flex-wrap gap-3">
              <Link href="/dashboard/history" className="clay-control clay-focus px-4 py-2 font-semibold">View in History</Link>
              <Link href="/dashboard/appointments" className="clay-control clay-focus px-4 py-2 font-semibold">View Appointments</Link>
              <ClayButton variant="primary" onClick={() => { resetSession(); setCaptions([]); setPhase("precall"); }}>
                {COPY.startNewCall}
              </ClayButton>
            </div>
          </BentoTile>
        </BentoGrid>
      )}
    </main>
  );
}

export default function PatientCallPage() {
  return (
    <CallSessionProvider>
      <PatientCallInner />
    </CallSessionProvider>
  );
}
