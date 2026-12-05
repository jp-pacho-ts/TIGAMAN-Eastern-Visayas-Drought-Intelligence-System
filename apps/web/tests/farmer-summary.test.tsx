import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { FarmerSummary } from "@/components/farmer-summary";
import { LangProvider } from "@/lib/i18n";
import { DICT } from "@/lib/i18n-text";

const rows = [
  { province: "PH-LEY", name: "Leyte", now: 1, next: 0 },
  { province: "PH-BIL", name: "Biliran", now: null, next: 2 },
];

const show = () =>
  render(
    <LangProvider>
      <FarmerSummary rows={rows} monthText="November 2026" />
    </LangProvider>,
  );

afterEach(() => localStorage.clear());

describe("FarmerSummary", () => {
  it("shows plain words in English by default", () => {
    show();
    expect(screen.getByText("Dry")).toBeInTheDocument();
    expect(screen.getByText("No data")).toBeInTheDocument();
  });

  it("uses the saved language", async () => {
    localStorage.setItem("tigaman-lang", "war");
    show();
    expect(await screen.findByText("Mamara")).toBeInTheDocument();
    expect(screen.getByText("Mamara gud")).toBeInTheDocument();
    expect(screen.getByText(/Tipigi an tubig/)).toBeInTheDocument(); // a province is dry, so the dry advice shows
  });
});

describe("dictionary", () => {
  it("has every English key in each language", () => {
    for (const d of Object.values(DICT)) expect(Object.keys(d).sort()).toEqual(Object.keys(DICT.en).sort());
  });
});
