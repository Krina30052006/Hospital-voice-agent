"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";
import { ClayChip } from "@/components/ClayChip";

export default function AdminLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const resp = await fetch("/api/dashboard/auth/admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email, password }),
      });
      if (!resp.ok) {
        setError("Invalid email or password.");
        return;
      }
      window.location.assign("/admin");
    } catch {
      setError("Unable to sign in right now.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen py-8">
      <BentoGrid>
        <BentoTile title="Staff & Admin Login" size="L" fill="lilac">
          <div className="mb-3">
            <ClayChip fill="peach">Admin Only</ClayChip>
          </div>
          <form onSubmit={handleSubmit} autoComplete="off" className="space-y-4">
            <div>
              <label htmlFor="admin-email" className="block text-sm font-semibold mb-1">Staff email</label>
              <input
                id="admin-email"
                type="email"
                required
                autoComplete="off"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white"
              />
            </div>
            <div>
              <label htmlFor="admin-password" className="block text-sm font-semibold mb-1">Password</label>
              <input
                id="admin-password"
                type="password"
                required
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white"
              />
            </div>
            {error && <p role="alert" aria-live="polite" className="text-sm font-semibold text-red-700">{error}</p>}
            <ClayButton type="submit" variant="primary" disabled={loading}>
              {loading ? "Signing in..." : "Sign in to Admin"}
            </ClayButton>
          </form>
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
