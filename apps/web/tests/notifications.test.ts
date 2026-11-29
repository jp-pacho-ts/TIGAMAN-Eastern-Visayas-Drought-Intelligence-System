import { describe, expect, it } from "vitest";
import { adminNotices, publicNotices } from "@/lib/notifications";

const names = { "PH-LEY": "Leyte", "PH-BIL": "Biliran" };

describe("publicNotices", () => {
  it("flags drought now, a worse outlook and the newest data month; never missing data", () => {
    const climate = [
      { province: "PH-LEY", observation_month: "2025-11", drought_class: 1, drought_label: "Moderate drought" },
      { province: "PH-BIL", observation_month: "2025-11", drought_class: 0, drought_label: "No drought" },
      { province: "PH-SLE", observation_month: "2025-11", drought_class: null, drought_label: "No data" },
    ];
    const predictions = [
      { province: "PH-BIL", forecast_month: "2025-12", knn: { derived_class: 2, label: "Severe drought" } },
      { province: "PH-LEY", forecast_month: "2025-12", knn: { derived_class: 1, label: "Moderate drought" } },
      { province: "PH-SLE", forecast_month: "2025-12", knn: { derived_class: 3, label: "Extreme drought" } },
    ];
    const ids = publicNotices(climate, predictions, names, "2025-11").map((n) => n.id);
    expect(ids).toEqual(["drought-PH-LEY-2025-11", "outlook-PH-BIL-2025-12", "data-2025-11"]);
  });
});

describe("adminNotices", () => {
  it("keeps imports, generated predictions and failed sign-ins; marks failed imports", () => {
    const base = { created_at: "2025-11-01T00:00:00Z", user_email: "a@b.c", metadata: {} };
    const out = adminNotices([
      { ...base, id: 1, action: "datasets_list" },
      { ...base, id: 2, action: "datasets_import", metadata: { outcome: "CONFLICT" } },
      { ...base, id: 3, action: "datasets_import", metadata: { outcome: "imported" } },
      { ...base, id: 4, action: "login_failure" },
    ]);
    expect(out.map((n) => n.title)).toEqual(["Dataset import failed", "Dataset import", "Failed sign-in attempt"]);
  });
});
