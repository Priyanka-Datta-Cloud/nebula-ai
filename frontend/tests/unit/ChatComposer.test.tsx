import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ChatComposer } from "@/components/chat/ChatComposer";

describe("ChatComposer", () => {
  it("calls onSend with the typed message when Enter is pressed", async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ChatComposer onSend={onSend} disabled={false} />);

    const textarea = screen.getByPlaceholderText(/message your assistant/i);
    await user.type(textarea, "Hello there{enter}");

    expect(onSend).toHaveBeenCalledWith("Hello there");
  });

  it("does not call onSend for an empty message", async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ChatComposer onSend={onSend} disabled={false} />);

    const button = screen.getByLabelText(/send message/i);
    await user.click(button);

    expect(onSend).not.toHaveBeenCalled();
  });

  it("disables the composer while a response is streaming", () => {
    render(<ChatComposer onSend={vi.fn()} disabled={true} />);
    const textarea = screen.getByPlaceholderText(/nebula is thinking/i);
    expect(textarea).toBeDisabled();
  });

  it("does not send a message while disabled", async () => {
    const onSend = vi.fn();
    render(<ChatComposer onSend={onSend} disabled={true} />);
    const button = screen.getByLabelText(/send message/i);
    expect(button).toBeDisabled();
  });
});
