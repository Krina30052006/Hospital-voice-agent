"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { DataTable } from "@/components/DataTable";

interface CallRow {
  id: string;
  call_id: string;
  outcome?: string;
  resolved?: boolean;
  p95_latency_ms?: number;
}

export default function CallsListPage() {
  const [rows, setRows] = useState<CallRow[]>([]);

  useEffect(() => {
    fetch("/api/dashboard/calls")
      .then((r) => r.json())
      .then((j) => {
        if (j.success) {
          setRows((j.data.items || []).map((c: Record<string, unknown>) => ({ ...c, id: String(c._id || c.call_id) })));
        }
      })
      .catch(() => {});
  }, []);

  return (
    <main className="min-h-screen py-6">
      <div className="px-8 mb-2 flex items-center justify-between">
        <h1 className="text-2xl font-semibold" style={{ fontFamily: "var(--font-display), sans-serif" }}>
          Call Logs
        </h1>
        <Link href="/dashboard" className="clay-control clay-focus px-4 py-2 font-semibold">
          Back
        </Link>
      </div>
      <BentoGrid>
        <BentoTile title="Recent calls" size="Wide" fill="sky">
          <DataTable
            columns={[
              {
                key: "call_id",
                label: "Call ID",
                render: (r) => (
                  <Link href={`/dashboard/calls/${r.call_id}`} className="underline font-semibold">
                    {r.call_id}
                  </Link>
                ),
              },
              { key: "outcome", label: "Outcome" },
              { key: "resolved", label: "Resolved" },
              { key: "p95_latency_ms", label: "P95 (ms)" },
            ]}
            rows={rows}
          />
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
