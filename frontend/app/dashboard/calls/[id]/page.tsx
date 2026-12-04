"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";

export default function CallDetailPage() {
  const params = useParams<{ id: string }>();
  const callId = params.id;
  const [call, setCall] = useState<Record<string, unknown> | null>(null);
  const [audit, setAudit] = useState<Array<Record<string, unknown>>>([]);

  useEffect(() => {
    fetch(`/api/dashboard/calls/${callId}`)
      .then((r) => r.json())
      .then((j) => {
        if (j.success) setCall(j.data);
      })
      .catch(() => {});

    fetch(`/api/dashboard/calls/${callId}/audit`)
      .then((r) => r.json())
      .then((j) => {
        if (j.success) setAudit(j.data.items || []);
      })
      .catch(() => {});
  }, [callId]);

  const turns = (call?.turns as Array<Record<string, unknown>>) || [];

  return (
    <main className="min-h-screen py-6">
      <div className="px-8 mb-2 flex items-center justify-between">
        <h1 className="text-2xl font-semibold" style={{ fontFamily: "var(--font-display), sans-serif" }}>
          Call Detail · {callId}
        </h1>
        <Link href="/dashboard/calls" className="clay-control clay-focus px-4 py-2 font-semibold">
          Back
        </Link>
      </div>
      <BentoGrid>
        <BentoTile title="Summary" size="M" fill="sky">
          <p><strong>Outcome:</strong> {String(call?.outcome ?? "—")}</p>
          <p><strong>Resolved:</strong> {String(call?.resolved ?? false)}</p>
          <p><strong>Cost:</strong> ${String(call?.cost_usd ?? 0)}</p>
        </BentoTile>
        <BentoTile title="Turn timeline" size="XL" fill="lilac">
          <div className="space-y-3">
            {turns.map((t, i) => (
              <div key={i} className="clay-control p-3 text-sm" style={{ "--fill": "var(--clay-sky)" } as React.CSSProperties}>
                <div className="font-semibold">Turn {String(t.turn ?? i + 1)} · {String(t.turn_latency_ms ?? 0)} ms</div>
                <div className="text-[var(--ink-soft)]">{String(t.transcript ?? "")}</div>
              </div>
            ))}
          </div>
        </BentoTile>
        <BentoTile title="Audit trail" size="Wide" fill="butter">
          <pre className="text-xs overflow-x-auto">{JSON.stringify(audit, null, 2)}</pre>
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
