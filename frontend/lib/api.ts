/** Single client for talking to the NEBULA backend. Components never call fetch() directly
 * against the backend — see docs/CODING_STANDARDS.md. */

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api";

export type Conversation = {
  id: string;
  title: string;
  updated_at: string;
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  tool_name: string | null;
  created_at: string;
};

export type Memory = {
  id: string;
  domain: string;
  category: string;
  content: string;
  created_at: string;
  updated_at: string;
};

export type Task = {
  id: string;
  title: string;
  description: string | null;
  status: "todo" | "in_progress" | "done";
  priority: "low" | "medium" | "high";
  due_date: string | null;
  created_at: string;
  updated_at: string;
};

export type Preference = { key: string; value: string };

export type ChatStreamEvent =
  | { type: "conversation"; conversation_id: string }
  | { type: "token"; text: string }
  | { type: "tool_call"; name: string; arguments: Record<string, unknown>; result: string; ok: boolean }
  | { type: "done"; message_id: string }
  | { type: "error"; message: string };

/** Streams a chat response via SSE, calling onEvent for every parsed event. */
export async function streamChat(
  conversationId: string | null,
  message: string,
  onEvent: (event: ChatStreamEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ conversation_id: conversationId, message }),
    signal,
  });

  if (!response.ok || !response.body) {
    throw new Error(`Chat request failed: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() ?? "";

    for (const chunk of chunks) {
      const lines = chunk.split("\n");
      let eventType = "message";
      let data = "";
      for (const line of lines) {
        if (line.startsWith("event:")) eventType = line.slice(6).trim();
        if (line.startsWith("data:")) data += line.slice(5).trim();
      }
      if (!data) continue;
      try {
        const parsed = JSON.parse(data);
        onEvent({ type: eventType, ...parsed } as ChatStreamEvent);
      } catch {
        // ignore malformed SSE chunk
      }
    }
  }
}

export async function listConversations(): Promise<Conversation[]> {
  const res = await fetch(`${API_URL}/chat/conversations`);
  if (!res.ok) throw new Error("Failed to load conversations");
  return res.json();
}

export async function getConversation(
  id: string
): Promise<{ id: string; title: string; messages: ChatMessage[] }> {
  const res = await fetch(`${API_URL}/chat/conversations/${id}`);
  if (!res.ok) throw new Error("Failed to load conversation");
  return res.json();
}

export async function listMemories(): Promise<Memory[]> {
  const res = await fetch(`${API_URL}/memory`);
  if (!res.ok) throw new Error("Failed to load memories");
  return res.json();
}

export async function deleteMemory(id: string): Promise<void> {
  const res = await fetch(`${API_URL}/memory/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Failed to delete memory");
}

export async function listTasks(status?: string): Promise<Task[]> {
  const url = status ? `${API_URL}/tasks?status=${status}` : `${API_URL}/tasks`;
  const res = await fetch(url);
  if (!res.ok) throw new Error("Failed to load tasks");
  return res.json();
}

export async function updateTask(id: string, fields: Partial<Task>): Promise<Task> {
  const res = await fetch(`${API_URL}/tasks/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(fields),
  });
  if (!res.ok) throw new Error("Failed to update task");
  return res.json();
}

export async function createTask(fields: {
  title: string;
  description?: string;
  priority?: string;
}): Promise<Task> {
  const res = await fetch(`${API_URL}/tasks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(fields),
  });
  if (!res.ok) throw new Error("Failed to create task");
  return res.json();
}

export async function listPreferences(): Promise<Preference[]> {
  const res = await fetch(`${API_URL}/preferences`);
  if (!res.ok) throw new Error("Failed to load preferences");
  return res.json();
}

export async function setPreference(key: string, value: string): Promise<Preference> {
  const res = await fetch(`${API_URL}/preferences/${key}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ value }),
  });
  if (!res.ok) throw new Error("Failed to save preference");
  return res.json();
}
