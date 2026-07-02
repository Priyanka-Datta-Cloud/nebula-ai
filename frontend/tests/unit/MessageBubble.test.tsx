import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { MessageBubble } from "@/components/chat/MessageBubble";

describe("MessageBubble", () => {
  it("renders user message content", () => {
    render(<MessageBubble role="user" content="Hello NEBULA" />);
    expect(screen.getByText("Hello NEBULA")).toBeInTheDocument();
  });

  it("renders assistant messages with the NebulaCore avatar", () => {
    const { container } = render(<MessageBubble role="assistant" content="Hi there" />);
    expect(screen.getByText("Hi there")).toBeInTheDocument();
    // NebulaCore renders as an aria-hidden div — assistant bubbles should show it, user bubbles shouldn't.
    expect(container.querySelector('[aria-hidden="true"]')).not.toBeNull();
  });

  it("does not render the NebulaCore avatar for user messages", () => {
    const { container } = render(<MessageBubble role="user" content="test" />);
    expect(container.querySelector('[aria-hidden="true"]')).toBeNull();
  });
});
