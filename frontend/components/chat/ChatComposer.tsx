"use client";

import { useState, KeyboardEvent } from "react";
import { ArrowUp } from "lucide-react";
import { NebulaCore } from "@/components/ui/NebulaCore";

type Props = {
  onSend: (message: string) => void;
  disabled: boolean;
};

export function ChatComposer({ onSend, disabled }: Props) {
  const [value, setValue] = useState("");

  const submit = () => {
    if (!value.trim() || disabled) return;
    onSend(value.trim());
    setValue("");
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="flex items-end gap-3 rounded-2xl border border-border bg-surface p-3">
      <div className="pb-1.5">
        <NebulaCore size={22} pulse={disabled} />
      </div>
      <textarea
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        rows={1}
        placeholder={disabled ? "NEBULA is thinking..." : "Message your assistant..."}
        disabled={disabled}
        className="max-h-40 flex-1 resize-none bg-transparent text-[15px] text-text-primary placeholder:text-text-secondary focus:outline-none"
      />
      <button
        onClick={submit}
        disabled={disabled || !value.trim()}
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent-violet text-white transition-opacity disabled:opacity-30"
        aria-label="Send message"
      >
        <ArrowUp size={16} />
      </button>
    </div>
  );
}
