import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ConnectionStatus } from "@/components/shell/connection-status";
import { recordSynced } from "@/lib/pwa/sync";

const setOnline = (v: boolean) => {
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(v);
  act(() => {
    window.dispatchEvent(new Event(v ? "online" : "offline"));
  });
};

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  localStorage.clear();
});

describe("ConnectionStatus", () => {
  it("shows Online with text, not colour alone", () => {
    vi.spyOn(navigator, "onLine", "get").mockReturnValue(true);
    render(<ConnectionStatus />);
    expect(screen.getByRole("status")).toHaveTextContent("Online");
  });

  it("switches to Offline on the offline event and back", () => {
    vi.spyOn(navigator, "onLine", "get").mockReturnValue(true);
    render(<ConnectionStatus />);
    setOnline(false);
    expect(screen.getByRole("status")).toHaveTextContent("Offline");
    setOnline(true);
    expect(screen.getByRole("status")).toHaveTextContent("Online");
  });

  it("shows the last synced time", () => {
    recordSynced(new Date("2026-11-29T03:00:00Z"));
    vi.spyOn(navigator, "onLine", "get").mockReturnValue(true);
    render(<ConnectionStatus />);
    expect(screen.getByText(/Last synced/)).toBeInTheDocument();
    expect(screen.getByRole("status").querySelector("time")).toHaveAttribute("dateTime", "2026-11-29T03:00:00.000Z");
  });
});
