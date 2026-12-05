"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

export default function AdminAppointmentsPage() {
  const [items, setItems] = useState<any[]>([]);
  const [reason, setReason] = useState("");

  const load = useCallback(async () => {
    const resp = await fetch("/api/dashboard/admin/appointments", { credentials: "include" });
    if (resp.ok) {
      const j = await resp.json();
      setItems(j?.data?.appointments ?? []);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const cancelOnBehalf = async (id: string) => {
    if (!reason.trim()) return;
    const resp = await fetch(`/api/dashboard/admin/appointments/${id}/cancel`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ reason }),
    });
    if (resp.ok) {
      setReason("");
      await load();
    }
  };

  return (
    <main className="min-h-screen py-4 px-4 md:px-6 xl:px-8">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">All Appointments</h1>
        <Link href="/admin" className="underline text-sm font-semibold">Back to Admin</Link>
      </div>
      <div className="mb-4 flex gap-2 items-center">
        <input placeholder="Cancellation reason (required)" value={reason} onChange={(e) => setReason(e.target.value)} className="px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white w-80" />
      </div>
      <BentoGrid>
        {items.map((a) => (
          <BentoTile key={a._id} title={`${a.doctor_id} (${a.department_id})`} size="M" fill="sky">
            <p className="text-sm">Patient: {a.patient_id}</p>
            <p className="text-xs text-[var(--ink-soft)]">{a.start} • {a.status}</p>
            {a.status !== "cancelled" && (
              <ClayButton size="md" variant="danger" onClick={() => cancelOnBehalf(a._id)} className="mt-2">
                Cancel on behalf
              </ClayButton>
            )}
          </BentoTile>
        ))}
      </BentoGrid>
    </main>
  );
}
