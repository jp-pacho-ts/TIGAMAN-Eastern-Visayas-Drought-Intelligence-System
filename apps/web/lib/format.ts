import type { components } from "@tigaman/contracts/api";
import { DICT, type Lang, localeOf, severityText } from "@/lib/i18n-text";
import { severityFor } from "@/lib/severity";

export type ClimateRow = components["schemas"]["ClimateData"];
export type CategoryCounts = components["schemas"]["CategoryCounts"];

const utc = (ym: string) => new Date(`${ym}-01T00:00:00Z`);

/** "2025-11" -> "November 2025". */
export function monthLabel(ym: string, month: "long" | "short" = "long", lang: Lang = "en"): string {
  return utc(ym).toLocaleDateString(localeOf(lang), { month, year: "numeric", timeZone: "UTC" });
}

/** Signed number with a true minus sign. */
export function signed(n: number, digits = 2): string {
  const s = Math.abs(n).toFixed(digits);
  return n < 0 ? `−${s}` : s;
}

/** Plain meaning of an SPI-3 value: how the last three months' rain compares with normal. */
function spiMeaning(spi3: number, classId: number, lang: Lang): string {
  const w = DICT[lang].spiMeaning;
  if (classId >= 1 && classId <= 3) return w[classId];
  if (spi3 >= 1.5) return w[5];
  if (spi3 >= 0.5) return w[4];
  return w[0];
}

/** Plain-language status line. Missing SPI-3 reads "No data", never "No drought". */
export function statusSentence(provinceName: string, row: ClimateRow | undefined, month: string, lang: Lang = "en"): string {
  const t = DICT[lang];
  const m = monthLabel(month, "long", lang);
  if (!row || row.spi3 == null || row.drought_class == null) return t.noDataFor(provinceName, m);
  const rain = row.rainfall_mm == null ? t.rainNotRecorded : t.rainThisMonth(Math.round(row.rainfall_mm));
  const level = severityText(lang, row.drought_class, severityFor(row.drought_class).label);
  return `${provinceName}: ${level}, ${m}. ` + t.statusLead(spiMeaning(row.spi3, row.drought_class, lang), signed(row.spi3), rain);
}

/** Regional view is category counts, never an averaged SPI-3. */
export function regionalCountsText(c: CategoryCounts, lang: Lang = "en"): string {
  const total = c[0] + c[1] + c[2] + c[3] + c.missing;
  return DICT[lang].counts(c[1] + c[2] + c[3], total, c.missing);
}

/** Freshness from the data itself (newest available_at), never from the current clock. */
export function dataFreshness(rows: Pick<ClimateRow, "observation_month" | "available_at">[], lang: Lang = "en") {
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
    text: DICT[lang].dataThrough(monthLabel(newest.observation_month, "long", lang), released),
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

type Prediction = components["schemas"]["PredictionData"];

/** Regional outlook: counts of each KNN-derived class plus how many provinces' models disagree. Never an average. */
export function regionalOutlook(predictions: Prediction[]) {
  if (!predictions.length) return null;
  const counts: CategoryCounts = { 0: 0, 1: 0, 2: 0, 3: 0, missing: 0 };
  for (const p of predictions) {
    const c = p.knn.derived_class;
    if (c === 0 || c === 1 || c === 2 || c === 3) counts[c] += 1;
    else counts.missing += 1;
  }
  return {
    forecastMonth: predictions[0].forecast_month,
    counts,
    disagree: predictions.filter((p) => !p.models_agree).length,
    total: predictions.length,
  };
}
