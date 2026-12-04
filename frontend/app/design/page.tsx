"use client";

import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";
import { ClayChip } from "@/components/ClayChip";
import { DataTable } from "@/components/DataTable";
import { MetricTile } from "@/components/MetricTile";
import { Toast } from "@/components/Toast";
import { maskPhone } from "@/lib/mask";

export default function DesignPreviewPage() {
  return (
    <main className="min-h-screen py-6">
      <div className="px-8 mb-2">
        <h1
          className="text-3xl font-semibold text-[var(--ink)]"
          style={{ fontFamily: "var(--font-display), sans-serif" }}
        >
          Glassmorphism + Neo-Brutalism Design System
        </h1>
      </div>

      <BentoGrid>
        <MetricTile title="Calls today" value={142} status="neutral" size="S" />
        <MetricTile title="False confirmations" value={0} status="ok" size="S" subtitle="Target: 0" />
        <MetricTile title="P95 latency" value="1.8 s" status="warn" size="S" subtitle="Target: ≤ 2.0 s" />
        <MetricTile title="Cost per resolved call" value="\$0.011" status="ok" size="S" large />

        <BentoTile title="Buttons & Chips" size="L" fill="sky">
          <div className="flex flex-wrap gap-3 mb-4">
            <ClayButton variant="primary">Primary</ClayButton>
            <ClayButton variant="success">Yes, book it</ClayButton>
            <ClayButton variant="caution">Talk to a person</ClayButton>
            <ClayButton variant="danger" size="lg">Call 112</ClayButton>
            <ClayButton variant="primary" pressed>Pressed</ClayButton>
          </div>
          <div className="flex flex-wrap gap-2">
            <ClayChip label="OPD timings" />
            <ClayChip label="Cardiology" fill="var(--clay-mint)" />
            <ClayChip label="Emergency" fill="var(--clay-rose)" />
          </div>
        </BentoTile>

        <BentoTile title="Toasts & Masking" size="L" fill="lilac">
          <div className="space-y-3">
            <Toast message="Checking available slots..." type="info" />
            <Toast message="The slot was just taken. Pick another time." type="error" />
            <p className="text-sm text-[var(--ink-soft)]">
              Masked phone: <strong>{maskPhone("9820100001")}</strong>
            </p>
          </div>
        </BentoTile>

        <BentoTile title="Sample Table" size="Wide" fill="butter">
          <DataTable
            columns={[
              { key: "id", label: "Call ID" },
              { key: "phone", label: "Phone" },
              { key: "outcome", label: "Outcome" },
            ]}
            rows={[
              { id: "call-101", phone: maskPhone("9820100001"), outcome: "Booked" },
              { id: "call-102", phone: maskPhone("9820100002"), outcome: "Handoff" },
            ]}
          />
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
