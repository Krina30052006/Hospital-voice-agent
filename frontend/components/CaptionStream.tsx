"use client";

import React, { useRef } from "react";

export interface CaptionLine {
  id: string;
  speaker: "Agent" | "You";
  text: string;
  isFinal: boolean;
  interrupted?: boolean;
}

export function CaptionStream({ lines }: { lines: CaptionLine[] }) {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  return (
    <div className="flex flex-col h-48">
      <div
        aria-live="polite"
        className="flex-1 overflow-y-auto space-y-2 pr-2 text-[18px] leading-[1.6]"
      >
        {lines.length === 0 ? (
          <p className="text-[var(--ink-soft)]">Captions will appear here during the call.</p>
        ) : (
          lines.map((line) => (
            <p
              key={line.id}
              className={line.isFinal ? "text-[var(--ink)]" : "text-[var(--ink-soft)]"}
            >
              <span className="font-semibold">{line.speaker}: </span>
              {line.text}
              {line.interrupted ? (
                <span className="ml-2 text-xs text-[var(--ink-soft)]">(interrupted)</span>
              ) : null}
            </p>
          ))
        )}
        <div ref={bottomRef} />
      </div>
      <div className="mt-2 flex justify-end">
        <button
          type="button"
          onClick={() => bottomRef.current?.scrollIntoView({ behavior: "smooth" })}
          className="text-xs font-semibold text-[var(--ink-soft)] underline clay-focus"
        >
          Jump to latest
        </button>
      </div>
    </div>
  );
}
