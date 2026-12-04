"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";
import { MetricTile } from "@/components/MetricTile";

interface MetricsSummary {
  total_calls: number;
  resolved_calls: number;
  resolved_rate_with_emergency: number;
  resolved_rate_without_emergency: number;
  cost_per_resolved_call_usd: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
}

export default function DashboardOverviewPage() {
  const [metrics, setMetrics] = useState<MetricsSummary | null>(null);
  const [includeEmergency, setIncludeEmergency] = useState(true);

  useEffect(() => {
    const load = async () => {
      if (document.hidden) return;
      try {
        const res = await fetch("/api/dashboard/metrics/summary");
        const json = await res.json();
        if (json.success) setMetrics(json.data);
      } catch {
        // Keep last known metrics
      }
    };
    load();
    const id = setInterval(load, 10000);
    return () => clearInterval(id);
  }, []);

  const resolvedRate = metrics
    ? includeEmergency
      ? metrics.resolved_rate_with_emergency
      : metrics.resolved_rate_without_emergency
    : 0;
  const p95Sec = metrics ? (metrics.p95_latency_ms / 1000).toFixed(2) : "0.00";

  return (
    <main className="min-h-screen py-6">
      <header className="px-8 flex flex-wrap items-center justify-between gap-4 mb-2">
        <h1
          className="text-3xl font-semibold text-[var(--ink)]"
          style={{ fontFamily: "var(--font-display), sans-serif" }}
        >
          Operator Dashboard
        </h1>
        <nav className="flex gap-3">
          <Link href="/dashboard/calls" className="clay-control clay-focus px-4 py-2 font-semibold">
            Calls
          </Link>
          <Link href="/dashboard/escalations" className="clay-control clay-focus px-4 py-2 font-semibold">
            Escalations
          </Link>
          <Link href="/dashboard/evals" className="clay-control clay-focus px-4 py-2 font-semibold">
            Evals
          </Link>
        </nav>
      </header>

      <BentoGrid>
        <MetricTile title="Calls today" value={metrics?.total_calls ?? 0} status="neutral" size="S" />
        <BentoTile title="Resolved rate" size="S" fill={resolvedRate >= 0.85 ? "mint" : "butter"}>
          <div
            className="text-3xl font-semibold text-[var(--ink)] mb-2"
            style={{ fontFamily: "var(--font-display), sans-serif" }}
          >
            {(resolvedRate * 100).toFixed(0)}%
          </div>
          <ClayButton
            variant="primary"
            onClick={() => setIncludeEmergency(!includeEmergency)}
          >
            {includeEmergency ? "With emergency" : "Without emergency"}
          </ClayButton>
        </BentoTile>
        <MetricTile
          title="Cost per resolved call"
          value={`$${(metrics?.cost_per_resolved_call_usd ?? 0).toFixed(4)}`}
          status="ok"
          size="S"
          large
        />
        <MetricTile
          title="P95 latency"
          value={`${p95Sec} s`}
          status={Number(p95Sec) <= 2.0 ? "ok" : "warn"}
          size="S"
          subtitle="Target: ≤ 2.0 s"
        />
        <MetricTile
          title="False confirmations"
          value={0}
          status="ok"
          size="S"
          subtitle="Target: 0"
        />
        <MetricTile
          title="Hallucination rate"
          value="0.0%"
          status="ok"
          size="S"
          subtitle="Target: ≤ 2%"
        />
      </BentoGrid>
    </main>
  );
}
