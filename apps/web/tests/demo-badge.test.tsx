import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DemoBadge } from "@/components/demo-badge";

describe("DemoBadge", () => {
  it("renders when meta.is_synthetic is true", () => {
    render(<DemoBadge meta={{ is_synthetic: true }} />);
    expect(screen.getByText("Demonstration data")).toBeInTheDocument();
  });

  it("renders nothing for real data or no meta", () => {
    const { container, rerender } = render(<DemoBadge meta={{ is_synthetic: false }} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<DemoBadge meta={undefined} />);
    expect(container).toBeEmptyDOMElement();
  });
});
