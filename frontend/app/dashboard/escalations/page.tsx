"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";
import { maskPhone } from "@/lib/mask";

interface Escalation {
  _id: string;
  type: string;
  summary: string;
  callback_number?: string;
  status: string;
}

export default function EscalationsPage() {
  const [items, setItems] = useState<Escalation[]>([]);
  const [revealed, setRevealed] = useState<Record<string, boolean>>({});

  const load = () => {
    fetch("/api/dashboard/escalations")
      .then((r) => r.json())
      .then((j) => {
        if (j.success) setItems(j.data.items || []);
      })
      .catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const markDone = async (id: string) => {
    await fetch(`/api/dashboard/escalations/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: "closed" }),
    });
    load();
  };

  return (
    <main className="min-h-screen py-6">
      <div className="px-8 mb-2 flex items-center justify-between">
        <h1 className="text-2xl font-semibold" style={{ fontFamily: "var(--font-display), sans-serif" }}>
          Escalations
        </h1>
        <Link href="/dashboard" className="clay-control clay-focus px-4 py-2 font-semibold">
          Back
        </Link>
      </div>
      <BentoGrid>
        {items.map((esc) => (
          <BentoTile
            key={esc._id}
            title={esc.type === "emergency" ? "EMERGENCY" : "Handoff / Callback"}
            size="M"
            fill={esc.type === "emergency" ? "rose" : "peach"}
          >
            <p className="text-sm mb-2">{esc.summary}</p>
            {esc.callback_number ? (
              <p className="text-sm mb-3">
                <strong>Callback:</strong>{" "}
                {revealed[esc._id] ? esc.callback_number : maskPhone(esc.callback_number)}{" "}
                <button
                  type="button"
                  onClick={() => setRevealed((p) => ({ ...p, [esc._id]: true }))}
                  className="underline text-xs ml-2"
                >
                  Reveal
                </button>
              </p>
            ) : null}
            <ClayButton variant="success" onClick={() => markDone(esc._id)}>
              Mark closed
            </ClayButton>
          </BentoTile>
        ))}
      </BentoGrid>
    </main>
  );
}
