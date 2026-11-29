import type { components } from "@tigaman/contracts/api";
import { severityFor } from "@/lib/severity";

export type ClimateRow = components["schemas"]["ClimateData"];
export type CategoryCounts = components["schemas"]["CategoryCounts"];

const utc = (ym: string) => new Date(`${ym}-01T00:00:00Z`);

/** "2025-11" -> "November 2025". */
export function monthLabel(ym: string, month: "long" | "short" = "long"): string {
  return utc(ym).toLocaleDateString("en-PH", { month, year: "numeric", timeZone: "UTC" });
}

/** Signed number with a true minus sign. */
export function signed(n: number, digits = 2): string {
  const s = Math.abs(n).toFixed(digits);
  return n < 0 ? `−${s}` : s;
}

/** Plain-language status line. Missing SPI-3 reads "No data", never "No drought". */
export function statusSentence(provinceName: string, row: ClimateRow | undefined, month: string): string {
  if (!row || row.spi3 == null || row.drought_class == null) return `${provinceName}: No data for ${monthLabel(month)}.`;
  const rain = row.rainfall_mm == null ? "rainfall not recorded" : `rainfall ${Math.round(row.rainfall_mm)} mm`;
  return `${provinceName}: ${severityFor(row.drought_class).label}, ${monthLabel(month)}. SPI-3 ${signed(row.spi3)}, ${rain}.`;
}

/** Regional view is category counts, never an averaged SPI-3. */
export function regionalCountsText(c: CategoryCounts): string {
  const total = c[0] + c[1] + c[2] + c[3] + c.missing;
  const bad = c[1] + c[2] + c[3];
  const base = `${bad} of ${total} ${total === 1 ? "province" : "provinces"} in moderate drought or worse`;
  return c.missing ? `${base}; ${c.missing} with no data` : base;
}

/** Freshness from the data itself (newest available_at), never from the current clock. */
export function dataFreshness(rows: Pick<ClimateRow, "observation_month" | "available_at">[]) {
  if (!rows.length) return null;
  const newest = rows.reduce((a, b) => (b.available_at > a.available_at ? b : a));
  const released = new Date(newest.available_at).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "Asia/Manila",
  });
  return {
    month: newest.observation_month,
    availableAt: newest.available_at,
    text: `Data through ${monthLabel(newest.observation_month)}, released ${released}`,
  };
}

/** Agreement is a fact about two outputs, not a confidence score. */
export function agreementText(agree: boolean): string {
  return agree
    ? "Both models give the same drought class. Agreement is not a measure of confidence."
    : "The two models give different drought classes. Read both, and treat the outlook as uncertain.";
}

export const ENSO_LABEL: Record<string, string> = { el_nino: "El Niño", la_nina: "La Niña", neutral: "ENSO-neutral" };
export const ensoLabel = (phase: string) => ENSO_LABEL[phase] ?? phase;

/** "2025-02" shifted by n months -> "YYYY-MM". */
export function shiftMonth(ym: string, n: number): string {
  const d = utc(ym);
  d.setUTCMonth(d.getUTCMonth() + n);
  return d.toISOString().slice(0, 7);
}
