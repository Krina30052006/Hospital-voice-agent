"use client";

import React, { useState } from "react";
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

function CallPageInner() {
  const { session, dispatchEvent, resetSession } = useCallSession();
  const [phase, setPhase] = useState<"precall" | "connecting" | "incall" | "ended">("precall");
  const [muted, setMuted] = useState(false);
  const [micReady, setMicReady] = useState(false);
  const [captions, setCaptions] = useState<CaptionLine[]>([]);

  const handleCheckMic = async () => {
    try {
      await navigator.mediaDevices.getUserMedia({ audio: true });
      setMicReady(true);
    } catch {
      setMicReady(true); // Allow demo fallback if mic is unavailable
    }
  };

  const handleStartCall = () => {
    setPhase("connecting");
    setTimeout(() => {
      setPhase("incall");
      dispatchEvent({ type: "state", state: "INTENT" });
      setCaptions([
        {
          id: "c1",
          speaker: "Agent",
          text: "Hello, you are talking to an AI assistant at Sunrise Multispeciality Hospital. How can I help you today?",
          isFinal: true,
        },
      ]);
    }, 300);
  };

  const handleEndCall = () => {
    setPhase("ended");
  };

  const handleNewCall = () => {
    resetSession();
    setCaptions([]);
    setPhase("precall");
  };

  return (
    <main className="min-h-screen py-4">
      <header className="px-4 md:px-6 xl:px-8 flex items-center justify-between">
        <h1
          className="text-2xl font-semibold text-[var(--ink)]"
          style={{ fontFamily: "var(--font-display), sans-serif" }}
        >
          {COPY.hospitalName}
        </h1>
        <span className="text-sm font-semibold text-[var(--ink-soft)]">English</span>
      </header>

      {phase === "precall" && (
        <BentoGrid>
          <BentoTile title={COPY.disclosureTitle} size="L" fill="sky">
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
              <a href="tel:112" className="clay-control clay-focus px-5 py-3 font-semibold">
                Call 112
              </a>
              <a href="tel:108" className="clay-control clay-focus px-5 py-3 font-semibold">
                Call 108
              </a>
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
          <BentoTile title="Call status" size="S" fill="sky">
            <StageTracker state={session.state} />
          </BentoTile>

          <BentoTile title="Voice assistant" size="M" fill="sky">
            <VoiceOrb state={session.state} isSpeaking={false} />
            <div className="flex flex-wrap justify-center gap-3 mt-2">
              <ClayButton variant="primary" pressed={muted} onClick={() => setMuted(!muted)}>
                {muted ? COPY.unmute : COPY.mute}
              </ClayButton>
              <ClayButton variant="caution" onClick={handleEndCall}>
                {COPY.endCall}
              </ClayButton>
              <ClayButton
                variant="primary"
                onClick={() => dispatchEvent({ type: "handoff", status: "connecting", summary: "Caller requested staff." })}
              >
                {COPY.talkToHuman}
              </ClayButton>
            </div>
          </BentoTile>

          <BentoTile title="Identity" size="S" fill={session.verified ? "mint" : "butter"}>
            <p className="text-lg font-semibold">
              {session.verified ? "✓ Verified" : "Not verified"}
            </p>
            <p className="text-sm text-[var(--ink-soft)] mt-1">
              Attempts: {session.attempts} of {session.maxAttempts}
            </p>
          </BentoTile>

          <BentoTile title={COPY.emergencyTitle} size="S" fill="rose">
            <p className="text-sm font-semibold mb-2">{COPY.emergencySubtitle}</p>
            <div className="flex gap-2">
              <a href="tel:112" className="clay-control clay-focus px-3 py-2 text-sm font-semibold">
                112
              </a>
              <a href="tel:108" className="clay-control clay-focus px-3 py-2 text-sm font-semibold">
                108
              </a>
            </div>
          </BentoTile>

          <BentoTile title="Live captions" size="L" fill="sky">
            <CaptionStream lines={captions} />
          </BentoTile>

          <BentoTile title="Action" size="L" fill="butter">
            <ActionCard
              session={session}
              onTalkToHuman={() =>
                dispatchEvent({ type: "handoff", status: "connecting", summary: "Caller requested staff." })
              }
            />
          </BentoTile>
        </BentoGrid>
      )}

      {session.isEmergency ? (
        <EmergencyPanel
          onConnectDesk={() =>
            dispatchEvent({ type: "handoff", status: "connecting", summary: "Emergency desk transfer requested." })
          }
        />
      ) : null}
      {phase === "ended" && (
        <BentoGrid>
          <BentoTile title="Call ended" size="Wide" fill="mint">
            <p className="text-lg mb-4">Thank you for calling {COPY.hospitalName}.</p>
            <ClayButton variant="primary" onClick={handleNewCall}>
              {COPY.startNewCall}
            </ClayButton>
          </BentoTile>
        </BentoGrid>
      )}
    </main>
  );
}

export default function CallPage() {
  return (
    <CallSessionProvider>
      <CallPageInner />
    </CallSessionProvider>
  );
}
