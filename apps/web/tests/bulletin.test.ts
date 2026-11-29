import { describe, expect, it } from "vitest";
import { buildStories, regionHeadline } from "@/lib/bulletin";

const row = (province: string, drought_class: number | null, spi3: number | null) => ({
  province,
  observation_month: "2025-11",
  drought_class,
  drought_label: "",
  spi3,
  rainfall_mm: 100,
  data_source: "test",
  is_synthetic: true,
  available_at: "2025-12-10T00:00:00Z",
});
const names = { A: "Alpha", B: "Bravo", C: "Charlie", D: "Delta" };
const pred = (province: string, cls: number, agree: boolean) =>
  ({ province, forecast_month: "2025-12", models_agree: agree, knn: { derived_class: cls, label: "Severe drought" } }) as never;

describe("bulletin", () => {
  it("orders worst first, keeps missing data last and never calls it no drought", () => {
    const s = buildStories([row("A", 0, 0.4), row("B", 2, -1.7), row("C", null, null), row("D", 2, -1.9)], [], names, "2025-11");
    expect(s.map((x) => x.province)).toEqual(["D", "B", "A", "C"]);
    expect(s[0].headline).toBe("Delta in severe drought");
    expect(s[3].headline).toBe("Charlie: no data for Nov 2025");
    expect(s[3].classId).toBeNull();
    expect(s[2].headline).toBe("No drought in Alpha");
    expect(s[0].lead).toMatch(/^Rain over the past three months/);
  });

  it("labels the outlook experimental and notes disagreement", () => {
    const [s] = buildStories([row("A", 1, -1.2)], [pred("A", 2, false)], names, "2025-11");
    expect(s.outlook).toBe("Next month (Dec 2025, experimental): severe drought expected; the two models disagree.");
  });

  it("writes the region headline from counts", () => {
    const one = buildStories([row("A", 0, 0), row("B", 1, -1.1)], [], names, "2025-11");
    expect(regionHeadline(one, "2025-11")).toBe("Bravo in moderate drought, November 2025");
    const none = buildStories([row("A", 0, 0)], [], names, "2025-11");
    expect(regionHeadline(none, "2025-11")).toBe("No province in drought in November 2025");
  });
});
