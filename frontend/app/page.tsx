import Link from "next/link";
import { BentoGrid } from "@/components/BentoGrid";
import { BentoTile } from "@/components/BentoTile";
import { COPY } from "@/lib/copy";

export default function LandingPage() {
  return (
    <main className="min-h-screen py-4">
      <header className="px-4 md:px-6 xl:px-8 flex flex-wrap items-center justify-between gap-3">
        <span
          className="text-xl font-semibold text-[var(--ink)]"
          style={{ fontFamily: "var(--font-display), sans-serif" }}
        >
          {COPY.hospitalName}
        </span>
        <nav className="flex items-center gap-4 text-sm font-semibold">
          <a href="#departments" className="hover:underline">Departments</a>
          <a href="#how-it-works" className="hover:underline">How it works</a>
          <Link href="/login" className="clay-control clay-focus px-4 py-2">
            Login
          </Link>
        </nav>
      </header>

      <div className="mx-4 md:mx-6 xl:mx-8 mt-3 px-4 py-2 rounded-xl bg-[var(--clay-rose)] border border-[var(--ink)] flex flex-wrap items-center justify-between gap-2 text-sm font-semibold">
        <span>In an emergency call 112 or 108</span>
        <div className="flex gap-3">
          <a href="tel:112" className="underline">Call 112</a>
          <a href="tel:108" className="underline">Call 108</a>
        </div>
      </div>

      <BentoGrid>
        <BentoTile title={COPY.hospitalName} size="Wide" fill="sky">
          <p className="text-lg mb-4">
            Book appointments and get answers by talking to our AI assistant.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link href="/login" className="clay-control clay-focus px-5 py-3 font-semibold">
              Patient login
            </Link>
            <Link href="/register" className="clay-control clay-focus px-5 py-3 font-semibold">
              Create an account
            </Link>
          </div>
        </BentoTile>

        <BentoTile title="OPD Timings & Address" size="M" fill="mint">
          <p className="font-semibold">Mon–Sat, 9:00 AM – 5:00 PM IST</p>
          <p className="text-sm text-[var(--ink-soft)] mt-1">
            12 MG Road, Bandra West, Mumbai 400050
          </p>
        </BentoTile>

        <BentoTile title="Departments" size="M" fill="lilac">
          <ul id="departments" className="list-disc pl-5 space-y-1">
            <li>General Medicine</li>
            <li>Cardiology</li>
            <li>Dental</li>
          </ul>
        </BentoTile>

        <BentoTile title="How it works" size="L" fill="butter">
          <ol id="how-it-works" className="list-decimal pl-5 space-y-1">
            <li>Log in or create your patient account.</li>
            <li>Talk to the AI assistant from your dashboard.</li>
            <li>Get a verified appointment confirmation.</li>
          </ol>
        </BentoTile>

        <BentoTile title="Important Notice" size="L" fill="peach">
          <p className="text-sm">
            The assistant is an AI. It cannot give medical advice. Calls may be logged.
            Demo hospital with fictional data.
          </p>
        </BentoTile>
      </BentoGrid>

      <footer className="px-4 md:px-6 xl:px-8 mt-6 pt-4 border-t border-[var(--ink)]/20 flex flex-wrap items-center justify-between text-xs text-[var(--ink-soft)]">
        <span>© {COPY.hospitalName} (Demo)</span>
        <Link href="/admin/login" className="hover:underline">
          Staff login
        </Link>
      </footer>
    </main>
  );
}
