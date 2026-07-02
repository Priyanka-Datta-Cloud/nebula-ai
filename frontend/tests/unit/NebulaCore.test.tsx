import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import { NebulaCore } from "@/components/ui/NebulaCore";

describe("NebulaCore", () => {
  it("renders at the requested size", () => {
    const { container } = render(<NebulaCore size={64} />);
    const el = container.firstChild as HTMLElement;
    expect(el.style.width).toBe("64px");
    expect(el.style.height).toBe("64px");
  });

  it("applies the breathing animation class only when animated", () => {
    const { container: animated } = render(<NebulaCore animated />);
    const { container: still } = render(<NebulaCore />);
    expect((animated.firstChild as HTMLElement).className).toContain("animate-breathe");
    expect((still.firstChild as HTMLElement).className).not.toContain("animate-breathe");
  });

  it("applies the pulse class only when pulse is set (active generation indicator)", () => {
    const { container } = render(<NebulaCore pulse />);
    expect((container.firstChild as HTMLElement).className).toContain("animate-pulse-core");
  });
});
