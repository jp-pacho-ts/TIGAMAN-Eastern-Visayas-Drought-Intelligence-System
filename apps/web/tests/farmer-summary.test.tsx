import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { FarmerSummary } from "@/components/farmer-summary";

const rows = [
  { province: "PH-LEY", name: "Leyte", now: 1, next: 0 },
  { province: "PH-BIL", name: "Biliran", now: null, next: 2 },
];

describe("FarmerSummary", () => {
  it("shows plain words, switches language and flags unreviewed drafts", () => {
    render(<FarmerSummary rows={rows} monthText="November 2026" />);
    expect(screen.getByText("Dry")).toBeInTheDocument();
    expect(screen.getByText("No data")).toBeInTheDocument();
    expect(screen.queryByText(/not yet reviewed/)).toBeNull();

    fireEvent.click(screen.getByRole("radio", { name: "Waray" }));
    expect(screen.getByText("Mamara")).toBeInTheDocument();
    expect(screen.getByText("Mamara gud")).toBeInTheDocument();
    expect(screen.getByText(/not yet reviewed/)).toBeInTheDocument();
    expect(screen.getByText(/Tipigi an tubig/)).toBeInTheDocument(); // a province is dry, so the dry advice shows
  });
});
