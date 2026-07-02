"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { Preference, listPreferences, setPreference } from "@/lib/api";

const SUGGESTED_KEYS = ["response_style", "tone", "timezone", "focus_area"];

export default function SettingsPage() {
  const [preferences, setPreferences] = useState<Preference[]>([]);
  const [newKey, setNewKey] = useState("");
  const [newValue, setNewValue] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    listPreferences().then(setPreferences).catch(() => {});
  }, []);

  async function save(key: string, value: string) {
    if (!key.trim() || !value.trim()) return;
    setSaving(true);
    const updated = await setPreference(key.trim(), value.trim());
    setPreferences((prev) => {
      const exists = prev.find((p) => p.key === updated.key);
      return exists
        ? prev.map((p) => (p.key === updated.key ? updated : p))
        : [...prev, updated];
    });
    setSaving(false);
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-2xl px-8 py-10">
        <h1 className="font-display text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-1 text-sm text-text-secondary">
          These preferences are injected into every conversation with your assistant.
        </p>

        <div className="mt-8 flex flex-col gap-3">
          {preferences.map((pref) => (
            <div key={pref.key} className="rounded-lg border border-border bg-surface p-4">
              <label className="text-xs font-medium uppercase tracking-wider text-text-secondary">
                {pref.key}
              </label>
              <input
                defaultValue={pref.value}
                onBlur={(e) => save(pref.key, e.target.value)}
                className="mt-1 w-full bg-transparent text-sm text-text-primary focus:outline-none"
              />
            </div>
          ))}
        </div>

        <div className="mt-6 rounded-lg border border-dashed border-border p-4">
          <p className="mb-3 text-xs font-medium uppercase tracking-wider text-text-secondary">
            Add a preference
          </p>
          <div className="flex gap-2">
            <input
              list="suggested-keys"
              placeholder="key, e.g. response_style"
              value={newKey}
              onChange={(e) => setNewKey(e.target.value)}
              className="w-40 rounded-lg border border-border bg-void px-3 py-2 text-sm text-text-primary placeholder:text-text-secondary focus:outline-none"
            />
            <datalist id="suggested-keys">
              {SUGGESTED_KEYS.map((k) => (
                <option key={k} value={k} />
              ))}
            </datalist>
            <input
              placeholder="value, e.g. concise and direct"
              value={newValue}
              onChange={(e) => setNewValue(e.target.value)}
              className="flex-1 rounded-lg border border-border bg-void px-3 py-2 text-sm text-text-primary placeholder:text-text-secondary focus:outline-none"
            />
            <button
              onClick={() => {
                save(newKey, newValue);
                setNewKey("");
                setNewValue("");
              }}
              disabled={saving}
              className="rounded-lg bg-accent-violet px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
            >
              Save
            </button>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
