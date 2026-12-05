"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

export default function AdminKnowledgePage() {
  const [chunks, setChunks] = useState<any[]>([]);
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");

  const load = useCallback(async () => {
    const resp = await fetch("/api/dashboard/admin/kb", { credentials: "include" });
    if (resp.ok) {
      const j = await resp.json();
      setChunks(j?.data?.chunks ?? []);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const addChunk = async (e: React.FormEvent) => {
    e.preventDefault();
    const resp = await fetch("/api/dashboard/admin/kb", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ title, text }),
    });
    if (resp.ok) {
      setTitle("");
      setText("");
      await load();
    }
  };

  const deleteChunk = async (id: string) => {
    const resp = await fetch(`/api/dashboard/admin/kb/${id}`, { method: "DELETE", credentials: "include" });
    if (resp.ok) await load();
  };

  return (
    <main className="min-h-screen py-4 px-4 md:px-6 xl:px-8">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">Knowledge Base</h1>
        <Link href="/admin" className="underline text-sm font-semibold">Back to Admin</Link>
      </div>
      <form onSubmit={addChunk} className="mb-4 flex flex-wrap gap-2">
        <input placeholder="Title" required value={title} onChange={(e) => setTitle(e.target.value)} className="px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
        <input placeholder="FAQ text" required value={text} onChange={(e) => setText(e.target.value)} className="px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white flex-1" />
        <ClayButton type="submit" variant="success">Add &amp; Re-embed</ClayButton>
      </form>
      <BentoGrid>
        {chunks.map((c) => (
          <BentoTile key={c._id} title={c.title} size="M" fill="butter">
            <p className="text-sm">{c.text}</p>
            <ClayButton size="md" variant="danger" onClick={() => deleteChunk(c._id)} className="mt-2">Delete</ClayButton>
          </BentoTile>
        ))}
      </BentoGrid>
    </main>
  );
}
