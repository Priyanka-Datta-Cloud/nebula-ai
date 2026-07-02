"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, Circle, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Memory, Task, listMemories, listTasks, updateTask, deleteMemory } from "@/lib/api";

export default function DashboardPage() {
  return (
    <Suspense>
      <DashboardContent />
    </Suspense>
  );
}

function DashboardContent() {
  const params = useSearchParams();
  const view = params.get("view") ?? "overview";

  const [tasks, setTasks] = useState<Task[]>([]);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    Promise.all([listTasks(), listMemories()])
      .then(([t, m]) => {
        setTasks(t);
        setMemories(m);
      })
      .catch(() => setLoadError(true));
  }, [view]);

  async function toggleTask(task: Task) {
    const nextStatus = task.status === "done" ? "todo" : "done";
    const updated = await updateTask(task.id, { status: nextStatus });
    setTasks((prev) => prev.map((t) => (t.id === task.id ? updated : t)));
  }

  async function removeMemory(id: string) {
    await deleteMemory(id);
    setMemories((prev) => prev.filter((m) => m.id !== id));
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-4xl px-8 py-10">
        <h1 className="font-display text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="mt-1 text-sm text-text-secondary">
          What your assistant is tracking for you.
        </p>

        {loadError && (
          <div className="mt-6 rounded-lg border border-accent-magenta/30 bg-accent-magenta/10 px-4 py-3 text-sm text-accent-magenta">
            Couldn't reach the NEBULA backend. Make sure it's running on :8000.
          </div>
        )}

        {(view === "overview" || view === "tasks") && (
          <section className="mt-8">
            <h2 className="font-display text-sm font-medium uppercase tracking-wider text-text-secondary">
              Tasks
            </h2>
            <div className="mt-3 flex flex-col gap-2">
              {tasks.length === 0 && !loadError && (
                <p className="text-sm text-text-secondary">
                  No tasks yet — ask your assistant to track something for you.
                </p>
              )}
              {tasks.map((task) => (
                <div
                  key={task.id}
                  className="flex items-center gap-3 rounded-lg border border-border bg-surface px-4 py-3"
                >
                  <button onClick={() => toggleTask(task)} aria-label="Toggle task status">
                    {task.status === "done" ? (
                      <CheckCircle2 size={18} className="text-accent-violet" />
                    ) : (
                      <Circle size={18} className="text-text-secondary" />
                    )}
                  </button>
                  <div className="flex-1">
                    <p
                      className={`text-sm ${
                        task.status === "done" ? "text-text-secondary line-through" : "text-text-primary"
                      }`}
                    >
                      {task.title}
                    </p>
                    {task.description && (
                      <p className="mt-0.5 text-xs text-text-secondary">{task.description}</p>
                    )}
                  </div>
                  <span className="rounded-full bg-surface-raised px-2 py-0.5 text-xs text-text-secondary">
                    {task.priority}
                  </span>
                </div>
              ))}
            </div>
          </section>
        )}

        {(view === "overview" || view === "memory") && (
          <section className="mt-10">
            <h2 className="font-display text-sm font-medium uppercase tracking-wider text-text-secondary">
              Memory
            </h2>
            <div className="mt-3 flex flex-col gap-2">
              {memories.length === 0 && !loadError && (
                <p className="text-sm text-text-secondary">
                  Nothing remembered yet — tell your assistant something durable and it'll save it.
                </p>
              )}
              {memories.map((memory) => (
                <div
                  key={memory.id}
                  className="flex items-center gap-3 rounded-lg border border-border bg-surface px-4 py-3"
                >
                  <span className="rounded-full bg-surface-raised px-2 py-0.5 text-xs text-accent-cyan">
                    {memory.category}
                  </span>
                  <p className="flex-1 text-sm text-text-primary">{memory.content}</p>
                  <button
                    onClick={() => removeMemory(memory.id)}
                    aria-label="Delete memory"
                    className="text-text-secondary hover:text-accent-magenta"
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </AppShell>
  );
}
