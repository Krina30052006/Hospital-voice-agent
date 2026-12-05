"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

interface CallSummary {
  call_id: string;
  started_at?: string;
  duration_seconds: number;
  intent: string;
  outcome: string;
  summary: string;
}

export default function PatientHistoryPage() {
  const [calls, setCalls] = useState<CallSummary[]>([]);
  const [selectedTurns, setSelectedTurns] = useState<{ turn: number; transcript: string }[] | null>(null);

  useEffect(() => {
    fetch("/api/dashboard/me/calls", { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => setCalls(j?.data?.calls ?? []))
      .catch(() => {});
  }, []);

  const openDetail = async (callId: string) => {
    const resp = await fetch(`/api/dashboard/me/calls/${callId}`, { credentials: "include" });
    if (resp.ok) {
      const json = await resp.json();
      setSelectedTurns(json?.data?.turns ?? []);
    }
  };

  return (
    <main className="min-h-screen py-4 px-4 md:px-6 xl:px-8">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">Call History</h1>
        <Link href="/dashboard" className="underline text-sm font-semibold">Back to dashboard</Link>
      </div>
      <BentoGrid>
        {calls.length === 0 ? (
          <BentoTile title="No previous calls" size="Wide" fill="sky">
            <p className="text-sm text-[var(--ink-soft)]">Your past calls will appear here.</p>
          </BentoTile>
        ) : (
          calls.map((c) => (
            <BentoTile key={c.call_id} title={c.intent} size="M" fill="butter">
              <p className="text-sm">{c.summary || "No summary"}</p>
              <p className="text-xs text-[var(--ink-soft)] mt-1">
                Outcome: {c.outcome} • {c.duration_seconds}s
              </p>
              <div className="mt-3">
                <ClayButton size="md" onClick={() => openDetail(c.call_id)}>View transcript</ClayButton>
              </div>
            </BentoTile>
          ))
        )}
        {selectedTurns && (
          <BentoTile title="Transcript" size="Wide" fill="lilac">
            <ul className="space-y-1 text-sm">
              {selectedTurns.map((t, idx) => (
                <li key={idx}>Turn {t.turn ?? idx + 1}: {t.transcript}</li>
              ))}
            </ul>
          </BentoTile>
        )}
      </BentoGrid>
    </main>
  );
}
