"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayChip } from "@/components/ClayChip";

interface ScenarioResult {
  id: number;
  name: string;
  passed: boolean;
  assertion: string;
  fault_injected?: boolean;
}

export default function EvalsPage() {
  const [scenarios, setScenarios] = useState<ScenarioResult[]>([]);

  useEffect(() => {
    fetch("/api/dashboard/evals/runs/latest")
      .then((r) => r.json())
      .then((j) => {
        if (j.success) setScenarios(j.data.scenarios || []);
      })
      .catch(() => {});
  }, []);

  return (
    <main className="min-h-screen py-6">
      <div className="px-8 mb-2 flex items-center justify-between">
        <h1 className="text-2xl font-semibold" style={{ fontFamily: "var(--font-display), sans-serif" }}>
          Evaluation Scenarios
        </h1>
        <Link href="/dashboard" className="clay-control clay-focus px-4 py-2 font-semibold">
          Back
        </Link>
      </div>
      <BentoGrid>
        {scenarios.map((s) => (
          <BentoTile
            key={s.id}
            title={`#${s.id} ${s.name}`}
            size="S"
            fill={s.passed ? "mint" : "rose"}
            footer={s.assertion}
          >
            <div className="flex items-center justify-between">
              <span className="text-xl font-semibold">{s.passed ? "PASS" : "FAIL"}</span>
              {s.fault_injected ? <ClayChip label="Fault injection" fill="var(--clay-butter)" /> : null}
            </div>
          </BentoTile>
        ))}
      </BentoGrid>
    </main>
  );
}
