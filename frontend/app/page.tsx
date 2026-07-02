import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { NebulaCore } from "@/components/ui/NebulaCore";

const MODULES = [
  {
    name: "Personal Assistant",
    status: "Live",
    description:
      "Chats with real memory. Tell it something once and it decides — on its own — whether it's worth carrying into every future conversation.",
  },
  {
    name: "Business AI",
    status: "Planned",
    description: "A CRM, an analytics view, and an advisor agent that shares the same memory as your personal assistant.",
  },
  {
    name: "Developer AI",
    status: "Planned",
    description: "A coding partner that reads your repo before it writes a line, and explains the tradeoff before the diff.",
  },
  {
    name: "Creator AI",
    status: "Planned",
    description: "A creative collaborator with a content calendar and a memory of every project you've started.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-void text-text-primary">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-2">
          <NebulaCore size={26} />
          <span className="font-display text-lg font-semibold tracking-tight">NEBULA</span>
        </div>
        <Link
          href="/chat"
          className="rounded-lg border border-border px-4 py-2 text-sm text-text-secondary transition-colors hover:border-accent-violet hover:text-text-primary"
        >
          Open Chat
        </Link>
      </header>

      <section className="mx-auto flex max-w-4xl flex-col items-center px-6 pb-24 pt-16 text-center">
        <NebulaCore size={120} animated />
        <h1 className="mt-10 font-display text-4xl font-semibold tracking-tight sm:text-6xl">
          One core. Every part of your work.
        </h1>
        <p className="mt-5 max-w-xl text-balance text-lg text-text-secondary">
          NEBULA holds your context once — your preferences, your goals, your ongoing work —
          and applies it everywhere, instead of making you re-explain yourself to a different
          AI for every task.
        </p>
        <Link
          href="/chat"
          className="group mt-9 flex items-center gap-2 rounded-lg bg-accent-violet px-6 py-3 text-sm font-medium text-white transition-shadow hover:shadow-[0_0_24px_-4px_rgba(139,108,255,0.6)]"
        >
          Talk to your assistant
          <ArrowRight size={16} className="transition-transform group-hover:translate-x-0.5" />
        </Link>
      </section>

      <section className="mx-auto max-w-5xl px-6 pb-28">
        <h2 className="font-display text-sm font-medium uppercase tracking-wider text-text-secondary">
          The operating system
        </h2>
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          {MODULES.map((mod) => (
            <div
              key={mod.name}
              className="rounded-xl border border-border bg-surface p-6"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-display text-lg font-semibold">{mod.name}</h3>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    mod.status === "Live"
                      ? "bg-accent-violet/15 text-accent-violet"
                      : "bg-surface-raised text-text-secondary"
                  }`}
                >
                  {mod.status}
                </span>
              </div>
              <p className="mt-2.5 text-sm leading-relaxed text-text-secondary">
                {mod.description}
              </p>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-border px-6 py-8 text-center text-xs text-text-secondary">
        NEBULA is an in-progress AI operating system. See the project docs for build status.
      </footer>
    </div>
  );
}
