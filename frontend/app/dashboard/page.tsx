"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

interface AppointmentItem {
  id: string;
  doctor: string;
  department: string;
  start: string;
  status: string;
}

interface CallItem {
  call_id: string;
  started_at?: string;
  intent: string;
  outcome: string;
  summary: string;
}

export default function PatientDashboardPage() {
  const [name, setName] = useState("there");
  const [nextAppt, setNextAppt] = useState<AppointmentItem | null>(null);
  const [calls, setCalls] = useState<CallItem[]>([]);

  useEffect(() => {
    fetch("/api/dashboard/me/profile", { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => {
        const full = j?.data?.name;
        if (full) setName(String(full).split(" ")[0]);
      })
      .catch(() => {});

    fetch("/api/dashboard/me/appointments?status=upcoming", { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => {
        const list = j?.data?.appointments ?? [];
        if (list.length > 0) setNextAppt(list[0]);
      })
      .catch(() => {});

    fetch("/api/dashboard/me/calls", { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => setCalls((j?.data?.calls ?? []).slice(0, 3)))
      .catch(() => {});
  }, []);

  const handleLogout = async () => {
    await fetch("/api/dashboard/auth/logout", { method: "POST", credentials: "include" });
    window.location.href = "/login";
  };

  return (
    <main className="min-h-screen py-4">
      <header className="px-4 md:px-6 xl:px-8 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold" style={{ fontFamily: "var(--font-display), sans-serif" }}>
          Hello, {name}
        </h1>
        <nav className="flex flex-wrap items-center gap-3 text-sm font-semibold">
          <Link href="/dashboard/call" className="underline">Talk to assistant</Link>
          <Link href="/dashboard/appointments" className="underline">Appointments</Link>
          <Link href="/dashboard/history" className="underline">History</Link>
          <Link href="/dashboard/profile" className="underline">Profile</Link>
          <ClayButton size="md" onClick={handleLogout}>Logout</ClayButton>
        </nav>
      </header>

      <div className="mx-4 md:mx-6 xl:mx-8 mt-3 px-4 py-2 rounded-xl bg-[var(--clay-rose)] border border-[var(--ink)] flex items-center justify-between text-sm font-semibold">
        <span>In an emergency call 112 or 108</span>
        <div className="flex gap-3">
          <a href="tel:112" className="underline">112</a>
          <a href="tel:108" className="underline">108</a>
        </div>
      </div>

      <BentoGrid>
        <BentoTile title="AI Voice Assistant" size="L" fill="sky">
          <p className="mb-4">Book, reschedule, cancel appointments, or ask hospital questions.</p>
          <Link href="/dashboard/call" className="clay-control clay-focus inline-block px-5 py-3 font-semibold">
            Talk to assistant
          </Link>
        </BentoTile>

        <BentoTile title="Next Appointment" size="L" fill="mint">
          {nextAppt ? (
            <div>
              <p className="font-semibold">{nextAppt.doctor} — {nextAppt.department}</p>
              <p className="text-sm text-[var(--ink-soft)] mt-1">{nextAppt.start}</p>
              <Link href="/dashboard/appointments" className="underline text-sm font-semibold mt-3 inline-block">
                Manage appointments
              </Link>
            </div>
          ) : (
            <p className="text-sm text-[var(--ink-soft)]">No upcoming appointments.</p>
          )}
        </BentoTile>

        <BentoTile title="Recent Activity" size="Wide" fill="butter">
          {calls.length === 0 ? (
            <p className="text-sm text-[var(--ink-soft)]">No recent calls yet.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {calls.map((c) => (
                <li key={c.call_id} className="flex justify-between border-b border-[var(--ink)]/10 pb-1">
                  <span>{c.summary || c.intent}</span>
                  <span className="text-[var(--ink-soft)]">{c.outcome}</span>
                </li>
              ))}
            </ul>
          )}
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
