import { Brain, CheckSquare, AlertTriangle } from "lucide-react";

type Props = {
  name: string;
  arguments: Record<string, unknown>;
  ok?: boolean;
};

const LABELS: Record<string, { icon: typeof Brain; label: (args: Record<string, unknown>) => string }> = {
  save_memory: {
    icon: Brain,
    label: (args) => `Remembered: ${String(args.content ?? "")}`,
  },
  create_task: {
    icon: CheckSquare,
    label: (args) => `Task created: ${String(args.title ?? "")}`,
  },
};

/** Shows what the agent actually did mid-conversation — real tool execution, made visible
 * rather than hidden, so memory/tasks never feel like a black box. See docs/MEMORY.md.
 * When a tool call fails (ok=false), this shows a distinct warning state rather than
 * pretending the action succeeded — see docs/AI_CORE.md "Failure recovery". */
export function ToolCallBadge({ name, arguments: args, ok = true }: Props) {
  if (!ok) {
    return (
      <div className="ml-9 flex items-center gap-2 rounded-lg border border-accent-magenta/30 bg-accent-magenta/10 px-3 py-1.5 text-xs text-accent-magenta">
        <AlertTriangle size={13} />
        {`Couldn't complete "${name.replace(/_/g, " ")}" — the assistant will try to recover.`}
      </div>
    );
  }

  const meta = LABELS[name];
  if (!meta) return null;
  const Icon = meta.icon;
  return (
    <div className="ml-9 flex items-center gap-2 rounded-lg border border-border bg-surface-raised px-3 py-1.5 text-xs text-text-secondary">
      <Icon size={13} className="text-accent-cyan" />
      {meta.label(args)}
    </div>
  );
}
