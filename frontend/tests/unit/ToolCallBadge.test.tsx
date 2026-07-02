import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ToolCallBadge } from "@/components/chat/ToolCallBadge";

describe("ToolCallBadge", () => {
  it("renders a human-readable label for save_memory calls", () => {
    render(<ToolCallBadge name="save_memory" arguments={{ content: "likes concise replies" }} />);
    expect(screen.getByText(/Remembered: likes concise replies/)).toBeInTheDocument();
  });

  it("renders a human-readable label for create_task calls", () => {
    render(<ToolCallBadge name="create_task" arguments={{ title: "Ship NEBULA" }} />);
    expect(screen.getByText(/Task created: Ship NEBULA/)).toBeInTheDocument();
  });

  it("renders nothing for an unknown tool name", () => {
    const { container } = render(<ToolCallBadge name="unknown_tool" arguments={{}} />);
    expect(container.firstChild).toBeNull();
  });
});
