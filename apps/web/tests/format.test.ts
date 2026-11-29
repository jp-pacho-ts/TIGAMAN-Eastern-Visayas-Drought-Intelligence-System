import { describe, expect, it, vi } from "vitest";
import { agreementText, dataFreshness, monthLabel, regionalCountsText, regionalOutlook, shiftMonth, statusSentence } from "@/lib/format";

const row = (over: Partial<Parameters<typeof statusSentence>[1] & object> = {}) => ({
  province: "PH-LEY",
  observation_month: "2025-11",
  rainfall_mm: 182.4,
  spi3: -1.224,
  drought_class: 1,
  drought_label: "Moderate drought",
  available_at: "2025-12-10T08:00:00+08:00",
  data_source: "x",
  is_synthetic: true,
  ...over,
});

describe("monthLabel", () => {
  it("spells out the month", () => expect(monthLabel("2025-11")).toBe("November 2025"));
});

describe("statusSentence", () => {
  it("states class, month, SPI-3 with a true minus and rainfall", () => {
    expect(statusSentence("Leyte", row(), "2025-11")).toBe(
      "Leyte: Moderate drought, November 2025. Rain over the past three months was below normal for this time of year (SPI-3 −1.22, 182 mm this month).",
    );
  });
  it("explains near-normal and wet conditions in plain words", () => {
    expect(statusSentence("Leyte", row({ spi3: -0.43, drought_class: 0 }), "2025-11")).toMatch(/close to normal/);
    expect(statusSentence("Leyte", row({ spi3: 1.6, drought_class: 0 }), "2025-11")).toMatch(/well above normal/);
  });
  it("labels the class from the contract JSON, not the API label", () => {
    expect(statusSentence("Leyte", row({ drought_class: 2, drought_label: "whatever" }), "2025-11")).toMatch(/Severe drought/);
  });
  it("says no data when SPI-3 is missing, never no drought", () => {
    const s = statusSentence("Leyte", row({ spi3: null, drought_class: null, rainfall_mm: null }), "2025-11");
    expect(s).toBe("Leyte: No data for November 2025.");
    expect(s).not.toMatch(/No drought/);
  });
  it("says no data when there is no row", () => {
    expect(statusSentence("Leyte", undefined, "2025-11")).toBe("Leyte: No data for November 2025.");
  });
});

describe("regionalCountsText", () => {
  it("counts moderate or worse out of all provinces", () => {
    expect(regionalCountsText({ 0: 3, 1: 2, 2: 1, 3: 0, missing: 0 })).toBe("3 of 6 provinces in moderate drought or worse");
  });
  it("uses the singular and names missing provinces separately", () => {
    expect(regionalCountsText({ 0: 4, 1: 1, 2: 0, 3: 0, missing: 1 })).toBe(
      "1 of 6 provinces in moderate drought or worse; 1 with no data",
    );
  });
});

describe("dataFreshness", () => {
  it("comes from the newest row's available_at and month, not the clock", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2030-01-01T00:00:00Z"));
    const f = dataFreshness([row(), row({ observation_month: "2025-12", available_at: "2026-01-10T08:00:00+08:00" })]);
    vi.useRealTimers();
    expect(f).toEqual({ month: "2025-12", availableAt: "2026-01-10T08:00:00+08:00", text: "Data through December 2025, released 10 Jan 2026" });
  });
  it("is null with no rows", () => expect(dataFreshness([])).toBeNull());
});

describe("agreementText", () => {
  it("states agreement without calling it confidence", () => {
    const t = agreementText(true);
    expect(t).toMatch(/same drought class/);
    expect(t).toMatch(/not a measure of confidence/);
  });
  it("states disagreement", () => expect(agreementText(false)).toMatch(/give different drought classes/));
});

describe("shiftMonth", () => {
  it("crosses year boundaries", () => {
    expect(shiftMonth("2025-02", -3)).toBe("2024-11");
    expect(shiftMonth("2025-12", 1)).toBe("2026-01");
  });
});

describe("regionalOutlook", () => {
  const p = (cls: number | null, agree: boolean, month = "2025-12") => ({
    province: "PH-LEY",
    forecast_month: month,
    issued_at: "2025-12-10T08:00:00+08:00",
    data_cutoff: "2025-12-10",
    decision_tree: { class: 0, label: "No drought" },
    knn: { spi3: 0, derived_class: cls, label: "x" },
    models_agree: agree,
    provider: "mock" as const,
    model_versions: null,
    is_synthetic: true,
  });
  it("counts KNN-derived classes and disagreements, never averages", () => {
    const r = regionalOutlook([p(0, true), p(0, false), p(2, false), p(null, true)] as never);
    expect(r).toEqual({ forecastMonth: "2025-12", counts: { 0: 2, 1: 0, 2: 1, 3: 0, missing: 1 }, disagree: 2, total: 4 });
  });
  it("returns null for no predictions", () => expect(regionalOutlook([])).toBeNull());
});
