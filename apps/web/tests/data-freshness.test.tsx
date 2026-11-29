import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DataFreshness } from "@/components/shell/data-freshness";

describe("DataFreshness", () => {
  it("names the data's latest month and release date, not the current time", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2031-05-05T05:05:00Z"));
    render(<DataFreshness rows={[{ observation_month: "2025-12", available_at: "2026-01-10T08:00:00+08:00" }]} />);
    vi.useRealTimers();
    expect(screen.getByText(/Data through December 2025, released 10 Jan 2026/)).toBeInTheDocument();
    expect(screen.queryByText(/2031/)).toBeNull();
  });
  it("renders nothing without rows", () => {
    const { container } = render(<DataFreshness rows={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
});
