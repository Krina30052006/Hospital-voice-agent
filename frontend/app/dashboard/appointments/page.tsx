"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

interface Appt {
  id: string;
  doctor: string;
  department: string;
  start: string;
  status: string;
}

export default function PatientAppointmentsPage() {
  const [tab, setTab] = useState<"upcoming" | "past" | "cancelled">("upcoming");
  const [items, setItems] = useState<Appt[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    const resp = await fetch(`/api/dashboard/me/appointments?status=${tab}`, { credentials: "include" });
    if (resp.ok) {
      const json = await resp.json();
      setItems(json?.data?.appointments ?? []);
    }
  }, [tab]);

  useEffect(() => {
    load();
  }, [load]);

  const handleCancel = async (id: string) => {
    setMessage(null);
    const resp = await fetch(`/api/dashboard/me/appointments/${id}/cancel`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({}),
    });
    const json = await resp.json().catch(() => ({}));
    if (resp.ok && json?.data?.readback_verified) {
      setMessage("Appointment cancelled.");
      await load();
    } else {
      setMessage("Not confirmed. Please try again or call reception.");
    }
  };

  return (
    <main className="min-h-screen py-4 px-4 md:px-6 xl:px-8">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">My Appointments</h1>
        <Link href="/dashboard" className="underline text-sm font-semibold">Back to dashboard</Link>
      </div>
      <div className="flex gap-2 mb-4">
        {(["upcoming", "past", "cancelled"] as const).map((t) => (
          <ClayButton key={t} pressed={tab === t} onClick={() => setTab(t)}>
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </ClayButton>
        ))}
      </div>
      {message && <p className="mb-3 text-sm font-semibold">{message}</p>}
      <BentoGrid>
        {items.length === 0 ? (
          <BentoTile title="No appointments" size="Wide" fill="sky">
            <p className="text-sm text-[var(--ink-soft)]">Nothing in {tab}.</p>
          </BentoTile>
        ) : (
          items.map((a) => (
            <BentoTile key={a.id} title={`${a.doctor} (${a.department})`} size="M" fill="mint">
              <p className="text-sm">{a.start}</p>
              <p className="text-xs text-[var(--ink-soft)] mt-1">Status: {a.status}</p>
              {tab === "upcoming" && (
                <div className="mt-3">
                  <ClayButton variant="danger" size="md" onClick={() => handleCancel(a.id)}>
                    Cancel
                  </ClayButton>
                </div>
              )}
            </BentoTile>
          ))
        )}
      </BentoGrid>
    </main>
  );
}
