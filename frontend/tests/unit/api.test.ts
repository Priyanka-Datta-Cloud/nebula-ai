import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { streamChat, type ChatStreamEvent } from "@/lib/api";

/** Builds a fake SSE ReadableStream body the way the real backend would emit it. */
function fakeSSEResponse(events: { event: string; data: object }[]): Response {
  const encoder = new TextEncoder();
  const body = events.map((e) => `event: ${e.event}\ndata: ${JSON.stringify(e.data)}\n\n`).join("");
  const stream = new ReadableStream({
    start(controller) {
      controller.enqueue(encoder.encode(body));
      controller.close();
    },
  });
  return new Response(stream, { status: 200 });
}

describe("streamChat", () => {
  const originalFetch = global.fetch;

  afterEach(() => {
    global.fetch = originalFetch;
  });

  it("parses conversation, token, and done events in order", async () => {
    global.fetch = vi.fn().mockResolvedValue(
      fakeSSEResponse([
        { event: "conversation", data: { conversation_id: "abc-123" } },
        { event: "token", data: { text: "Hello" } },
        { event: "token", data: { text: " world" } },
        { event: "done", data: { message_id: "msg-1" } },
      ])
    );

    const received: ChatStreamEvent[] = [];
    await streamChat(null, "hi", (event) => received.push(event));

    expect(received).toEqual([
      { type: "conversation", conversation_id: "abc-123" },
      { type: "token", text: "Hello" },
      { type: "token", text: " world" },
      { type: "done", message_id: "msg-1" },
    ]);
  });

  it("parses tool_call events with their arguments and result", async () => {
    global.fetch = vi.fn().mockResolvedValue(
      fakeSSEResponse([
        {
          event: "tool_call",
          data: { name: "save_memory", arguments: { content: "x" }, result: '{"saved":true}' },
        },
      ])
    );

    const received: ChatStreamEvent[] = [];
    await streamChat("conv-1", "remember x", (event) => received.push(event));

    expect(received[0]).toMatchObject({ type: "tool_call", name: "save_memory" });
  });

  it("throws when the response is not ok", async () => {
    global.fetch = vi.fn().mockResolvedValue(new Response(null, { status: 500 }));

    await expect(streamChat(null, "hi", () => {})).rejects.toThrow("Chat request failed");
  });
});
