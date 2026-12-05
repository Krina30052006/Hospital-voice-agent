"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { ClayButton } from "@/components/ClayButton";

export default function RegisterPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [dob, setDob] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password !== confirm) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      const resp = await fetch("/api/dashboard/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ name, email, phone, dob, password }),
      });
      if (!resp.ok) {
        const json = await resp.json().catch(() => ({}));
        setError(json?.detail?.message || "Registration failed. Please check your details.");
        return;
      }
      router.push("/dashboard");
    } catch {
      setError("Unable to register right now.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen py-8">
      <BentoGrid>
        <BentoTile title="Create Patient Account" size="L" fill="mint">
          <p className="text-sm text-[var(--ink-soft)] mb-3">
            We ask for your phone number and date of birth to link your hospital record.
          </p>
          <form onSubmit={handleSubmit} className="space-y-3">
            <div>
              <label htmlFor="name" className="block text-sm font-semibold mb-1">Full name</label>
              <input id="name" required autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
            </div>
            <div>
              <label htmlFor="email" className="block text-sm font-semibold mb-1">Email</label>
              <input id="email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label htmlFor="phone" className="block text-sm font-semibold mb-1">Phone</label>
                <input id="phone" type="tel" required autoComplete="tel" value={phone} onChange={(e) => setPhone(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
              </div>
              <div>
                <label htmlFor="dob" className="block text-sm font-semibold mb-1">Date of birth</label>
                <input id="dob" type="date" required value={dob} onChange={(e) => setDob(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
              </div>
            </div>
            <div>
              <label htmlFor="password" className="block text-sm font-semibold mb-1">Password (min 10 characters)</label>
              <input id="password" type="password" required minLength={10} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
            </div>
            <div>
              <label htmlFor="confirm" className="block text-sm font-semibold mb-1">Confirm password</label>
              <input id="confirm" type="password" required minLength={10} autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} className="w-full px-3 py-2 rounded-xl border-2 border-[var(--ink)] bg-white" />
            </div>
            {error && <p role="alert" aria-live="polite" className="text-sm font-semibold text-red-700">{error}</p>}
            <ClayButton type="submit" variant="success" disabled={loading}>
              {loading ? "Creating account..." : "Create account"}
            </ClayButton>
          </form>
          <p className="mt-4 text-sm">
            Already have an account? <Link href="/login" className="underline font-semibold">Sign in</Link>
          </p>
        </BentoTile>
      </BentoGrid>
    </main>
  );
}
