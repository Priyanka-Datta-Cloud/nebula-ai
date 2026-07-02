"use client";

import { useEffect, useRef, useState } from "react";
import { Plus } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { MessageBubble } from "@/components/chat/MessageBubble";
import { ToolCallBadge } from "@/components/chat/ToolCallBadge";
import { ChatComposer } from "@/components/chat/ChatComposer";
import {
  Conversation,
  listConversations,
  getConversation,
  streamChat,
} from "@/lib/api";

type DisplayMessage =
  | { kind: "message"; role: "user" | "assistant"; content: string }
  | { kind: "tool"; name: string; arguments: Record<string, unknown>; ok: boolean };

export default function ChatPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    listConversations()
      .then(setConversations)
      .catch(() => setError("Couldn't reach the NEBULA backend. Is it running on :8000?"));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function openConversation(id: string) {
    setConversationId(id);
    const detail = await getConversation(id);
    setMessages(
      detail.messages
        .filter((m) => m.role !== "tool")
        .map((m) => ({ kind: "message", role: m.role as "user" | "assistant", content: m.content }))
    );
  }

  function startNewConversation() {
    setConversationId(null);
    setMessages([]);
  }

  async function handleSend(text: string) {
    setError(null);
    setMessages((prev) => [...prev, { kind: "message", role: "user", content: text }]);
    setStreaming(true);

    let assistantText = "";
    let convoId = conversationId;

    setMessages((prev) => [...prev, { kind: "message", role: "assistant", content: "" }]);

    try {
      await streamChat(conversationId, text, (event) => {
        if (event.type === "conversation") {
          convoId = event.conversation_id;
          setConversationId(event.conversation_id);
        } else if (event.type === "token") {
          assistantText += event.text;
          setMessages((prev) => {
            const next = [...prev];
            next[next.length - 1] = { kind: "message", role: "assistant", content: assistantText };
            return next;
          });
        } else if (event.type === "tool_call") {
          setMessages((prev) => {
            const next = [...prev];
            // insert the tool badge before the in-progress assistant bubble
            next.splice(next.length - 1, 0, {
              kind: "tool",
              name: event.name,
              arguments: event.arguments,
              ok: event.ok,
            });
            return next;
          });
        } else if (event.type === "error") {
          setError(event.message);
        }
      });
    } catch {
      setError("Lost connection to NEBULA while generating a response.");
    } finally {
      setStreaming(false);
      if (convoId) {
        listConversations().then(setConversations).catch(() => {});
      }
    }
  }

  return (
    <AppShell>
      <div className="flex h-screen">
        <div className="w-64 shrink-0 border-r border-border p-4">
          <button
            onClick={startNewConversation}
            className="mb-4 flex w-full items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm text-text-secondary hover:border-accent-violet hover:text-text-primary"
          >
            <Plus size={15} /> New conversation
          </button>
          <div className="flex flex-col gap-1">
            {conversations.map((c) => (
              <button
                key={c.id}
                onClick={() => openConversation(c.id)}
                className={`truncate rounded-lg px-3 py-2 text-left text-sm ${
                  c.id === conversationId
                    ? "bg-surface-raised text-text-primary"
                    : "text-text-secondary hover:bg-surface-raised"
                }`}
              >
                {c.title}
              </button>
            ))}
          </div>
        </div>

        <div className="flex flex-1 flex-col">
          <div className="flex-1 overflow-y-auto px-8 py-6">
            {messages.length === 0 && (
              <div className="mx-auto mt-20 max-w-md text-center text-text-secondary">
                <p className="font-display text-lg text-text-primary">Your assistant remembers.</p>
                <p className="mt-2 text-sm">
                  Tell it a preference, a goal, or something to track — it'll decide what's worth
                  keeping for next time.
                </p>
              </div>
            )}
            <div className="mx-auto flex max-w-2xl flex-col gap-4">
              {messages.map((m, i) =>
                m.kind === "tool" ? (
                  <ToolCallBadge key={i} name={m.name} arguments={m.arguments} ok={m.ok} />
                ) : (
                  <MessageBubble key={i} role={m.role} content={m.content} />
                )
              )}
              {error && (
                <div className="rounded-lg border border-accent-magenta/30 bg-accent-magenta/10 px-4 py-2 text-sm text-accent-magenta">
                  {error}
                </div>
              )}
              <div ref={bottomRef} />
            </div>
          </div>

          <div className="mx-auto w-full max-w-2xl px-8 pb-6">
            <ChatComposer onSend={handleSend} disabled={streaming} />
          </div>
        </div>
      </div>
    </AppShell>
  );
}
