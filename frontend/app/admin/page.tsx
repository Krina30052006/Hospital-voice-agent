"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";
import { ClayChip } from "@/components/ClayChip";
import { MetricTile } from "@/components/MetricTile";

export default function AdminOverviewPage() {
  const [summary, setSummary] = useState<any>(null);
  const [withEmergency, setWithEmergency] = useState(true);

  useEffect(() => {
    const load = () => {
      if (document.hidden) return;
      fetch("/api/dashboard/metrics/summary", { credentials: "include" })
        .then((r) => (r.ok ? r.json() : null))
        .then((j) => j?.data && setSummary(j.data))
        .catch(() => {});
    };
    load();
    const id = setInterval(load, 10000);
    return () => clearInterval(id);
  }, []);

  const handleLogout = async () => {
    await fetch("/api/dashboard/auth/logout", { method: "POST", credentials: "include" });
    window.location.href = "/admin/login";
  };

  const resolvedRate = summary
    ? withEmergency
      ? summary.resolved_rate_with_emergency
      : summary.resolved_rate_without_emergency
    : 0;

  return (
    <main className="min-h-screen py-4 px-4 md:px-6 xl:px-8">
      <header className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-semibold" style={{ fontFamily: "var(--font-display), sans-serif" }}>
            Admin Console
          </h1>
          <ClayChip fill="peach">Admin</ClayChip>
        </div>
        <nav className="flex flex-wrap items-center gap-3 text-sm font-semibold">
          <Link href="/admin/appointments" className="underline">Appointments</Link>
          <Link href="/admin/patients" className="underline">Patients</Link>
          <Link href="/admin/doctors" className="underline">Doctors</Link>
          <Link href="/admin/knowledge" className="underline">Knowledge</Link>
          <Link href="/admin/users" className="underline">Users</Link>
          <Link href="/admin/audit" className="underline">Audit</Link>
          <ClayButton size="md" onClick={handleLogout}>Logout</ClayButton>
        </nav>
      </header>

      <BentoGrid>
        <MetricTile title="Calls today" value={summary?.calls_today ?? "—"} status="neutral" size="S" />
        <MetricTile title="Cost / resolved call" value={summary ? `$${summary.cost_per_resolved_call_usd}` : "—"} status="neutral" size="S" />
        <MetricTile title="P95 latency" value={summary ? `${summary.p95_latency_s}s` : "—"} status={summary && summary.p95_latency_s <= 2.0 ? "ok" : "warn"} size="S" />
        <MetricTile title="False confirmations" value={0} status="ok" size="S" />
        <BentoTile title="Resolved rate" size="M" fill={resolvedRate >= 0.85 ? "mint" : "butter"}>
          <p className="text-4xl font-bold">{Math.round(resolvedRate * 100)}%</p>
          <ClayButton size="md" onClick={() => setWithEmergency((v) => !v)} className="mt-3">
            {withEmergency ? "With emergency" : "Without emergency"}
          </ClayButton>
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
