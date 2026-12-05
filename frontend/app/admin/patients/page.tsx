"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

export default function AdminPatientsPage() {
  const [patients, setPatients] = useState<any[]>([]);
  const [revealed, setRevealed] = useState<Record<string, string>>({});

  useEffect(() => {
    fetch("/api/dashboard/admin/patients", { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => setPatients(j?.data?.patients ?? []))
      .catch(() => {});
  }, []);

  const revealPhone = async (id: string) => {
    const resp = await fetch(`/api/dashboard/admin/patients/${id}/reveal-phone`, {
      method: "POST",
      credentials: "include",
    });
    if (resp.ok) {
      const j = await resp.json();
      setRevealed((prev) => ({ ...prev, [id]: j?.data?.phone || "" }));
    }
  };

  return (
    <main className="min-h-screen py-4 px-4 md:px-6 xl:px-8">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">Patients</h1>
        <Link href="/admin" className="underline text-sm font-semibold">Back to Admin</Link>
      </div>
      <BentoGrid>
        {patients.map((p) => (
          <BentoTile key={p.id} title={p.name} size="M" fill="mint">
            <p className="text-sm">Phone: {revealed[p.id] || p.phone_masked}</p>
            {!revealed[p.id] && (
              <ClayButton size="md" onClick={() => revealPhone(p.id)} className="mt-2">
                Reveal phone (logged)
              </ClayButton>
            )}
          </BentoTile>
        ))}
      </BentoGrid>
    </main>
  );
}
