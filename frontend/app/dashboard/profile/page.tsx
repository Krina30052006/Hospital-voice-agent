"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

export default function PatientProfilePage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phoneMasked, setPhoneMasked] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/dashboard/me/profile", { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => {
        if (j?.data) {
          setName(j.data.name || "");
          setEmail(j.data.email || "");
          setPhoneMasked(j.data.phone_masked || "");
        }
      })
      .catch(() => {});
  }, []);

  const saveName = async (e: React.FormEvent) => {
    e.preventDefault();
    const resp = await fetch("/api/dashboard/me/profile", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ name }),
    });
    setStatusMsg(resp.ok ? "Name updated." : "Could not update name.");
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    const resp = await fetch("/api/dashboard/me/change-password", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    });
    setStatusMsg(resp.ok ? "Password updated." : "Could not update password.");
  };

  const deleteAccount = async () => {
    const resp = await fetch("/api/dashboard/me", { method: "DELETE", credentials: "include" });
    if (resp.ok) window.location.href = "/";
  };

  return (
    <main className="min-h-screen py-4 px-4 md:px-6 xl:px-8">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">My Profile</h1>
        <Link href="/dashboard" className="underline text-sm font-semibold">Back to dashboard</Link>
      </div>
      {statusMsg && <p className="mb-3 text-sm font-semibold">{statusMsg}</p>}
      <BentoGrid>
        <BentoTile title="Details" size="L" fill="sky">
          <form onSubmit={saveName} className="space-y-3">
            <p className="text-sm">Email: {email}</p>
            <p className="text-sm">Phone: {phoneMasked}</p>
            <div>
              <label htmlFor="prof-name" className="block text-sm font-semibold mb-1">Name</label>
              <input id="prof-name" value={name} onChange={(e) => setName(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
            </div>
            <ClayButton type="submit" variant="primary">Save name</ClayButton>
          </form>
        </BentoTile>
        <BentoTile title="Change Password" size="L" fill="mint">
          <form onSubmit={changePassword} className="space-y-3">
            <input type="password" placeholder="Current password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
            <input type="password" placeholder="New password (min 10 chars)" minLength={10} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
            <ClayButton type="submit" variant="success">Update password</ClayButton>
          </form>
          <div className="mt-4 pt-3 border-t border-[var(--ink)]/20">
            <ClayButton variant="danger" onClick={deleteAccount}>Delete my account</ClayButton>
          </div>
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
