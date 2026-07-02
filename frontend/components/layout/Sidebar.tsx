"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, MessageSquare, CheckSquare, Brain, Settings } from "lucide-react";
import { NebulaCore } from "@/components/ui/NebulaCore";

type NavItem = {
  href: string;
  label: string;
  icon: typeof LayoutDashboard;
};

// Deliberately a list, not hardcoded markup — Business/Developer/Creator entries append here
// in later phases without restructuring the sidebar. See docs/UI_GUIDELINES.md.
const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/chat", label: "Chat", icon: MessageSquare },
  { href: "/dashboard?view=tasks", label: "Tasks", icon: CheckSquare },
  { href: "/dashboard?view=memory", label: "Memory", icon: Brain },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex h-screen w-60 flex-col border-r border-border bg-surface px-4 py-5">
      <Link href="/" className="mb-8 flex items-center gap-2 px-2">
        <NebulaCore size={28} />
        <span className="font-display text-lg font-semibold tracking-tight text-text-primary">
          NEBULA
        </span>
      </Link>

      <nav className="flex flex-1 flex-col gap-1">
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href.split("?")[0];
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                active
                  ? "bg-surface-raised text-text-primary"
                  : "text-text-secondary hover:bg-surface-raised hover:text-text-primary"
              }`}
            >
              <Icon size={17} strokeWidth={1.8} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="rounded-lg border border-border px-3 py-2.5 text-xs text-text-secondary">
        Personal Assistant
        <div className="mt-0.5 text-text-primary">Gemini · live</div>
      </div>
    </aside>
  );
}
