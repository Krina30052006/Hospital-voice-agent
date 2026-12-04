"use client";

import React from "react";
import { SlotOption } from "@/lib/events";

export function SlotCard({
  slot,
  selected = false,
  taken = false,
  onSelect,
}: {
  slot: SlotOption;
  selected?: boolean;
  taken?: boolean;
  onSelect?: (slotId: string) => void;
}) {
  return (
    <button
      type="button"
      disabled={taken}
      onClick={() => onSelect?.(slot.slot_id)}
      style={{ "--fill": taken ? "var(--clay-peach)" : "var(--clay-sky)" } as React.CSSProperties}
      className={`clay-control clay-focus w-full text-left p-4 min-h-[48px] ${
        selected ? "clay-pressed" : ""
      } ${taken ? "opacity-60 cursor-not-allowed" : "cursor-pointer"}`}
    >
      <div className="font-semibold text-[var(--ink)]">{slot.doctor}</div>
      <div className="text-sm text-[var(--ink-soft)]">
        {slot.department} · {slot.start}
      </div>
      {taken ? <div className="text-xs font-semibold mt-1">Taken</div> : null}
    </button>
  );
}
