"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

function safeNext(raw: string | null): string {
  if (!raw || !raw.startsWith("/") || raw.startsWith("//")) return "/dashboard";
  return raw;
}

export default function PatientLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const resp = await fetch("/api/dashboard/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email, password }),
      });
      if (!resp.ok) {
        setError("Invalid email or password.");
        return;
      }
      const params = new URLSearchParams(window.location.search);
      window.location.assign(safeNext(params.get("next")));
    } catch {
      setError("Unable to sign in right now.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen py-8">
      <BentoGrid>
        <BentoTile title="Patient Login" size="L" fill="sky">
          <form onSubmit={handleSubmit} autoComplete="off" className="space-y-4">
            <div>
              <label htmlFor="email" className="block text-sm font-semibold mb-1">Email</label>
              <input
                id="email"
                type="email"
                required
                autoComplete="off"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white"
              />
            </div>
            <div>
              <label htmlFor="password" className="block text-sm font-semibold mb-1">Password</label>
              <div className="flex gap-2">
                <input
                  id="password"
                  type={showPw ? "text" : "password"}
                  required
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white"
                />
                <ClayButton type="button" onClick={() => setShowPw((s) => !s)}>
                  {showPw ? "Hide" : "Show"}
                </ClayButton>
              </div>
            </div>
            {error && (
              <p role="alert" aria-live="polite" className="text-sm font-semibold text-red-700">
                {error}
              </p>
            )}
            <ClayButton type="submit" variant="primary" disabled={loading}>
              {loading ? "Signing in..." : "Sign in"}
            </ClayButton>
          </form>
          <p className="mt-4 text-sm">
            New patient?{" "}
            <Link href="/register" className="underline font-semibold">
              Create an account
            </Link>
          </p>
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
