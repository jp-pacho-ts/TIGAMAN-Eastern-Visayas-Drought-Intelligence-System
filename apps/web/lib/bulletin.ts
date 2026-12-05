import type { components } from "@tigaman/contracts/api";
import { type ClimateRow, monthLabel, statusSentence } from "./format";
import { DICT, type Lang, severityText } from "./i18n-text";
import { severityFor } from "./severity";

type Prediction = components["schemas"]["PredictionData"];

export type Story = {
  province: string;
  name: string;
  classId: number | null;
  headline: string;
  lead: string;
  outlook: string | null;
};

function headlineFor(name: string, cls: number, lang: Lang): string {
  const t = DICT[lang];
  return cls === 0 ? t.headlineNone(name) : t.headlineDrought(name, severityText(lang, cls, severityFor(cls).label));
}

/** Worst first: higher class, then lower SPI-3. Missing data sorts last, never as "no drought". */
function rank(r: ClimateRow | undefined): number {
  if (!r || r.drought_class == null || r.spi3 == null) return -100;
  return r.drought_class * 10 - r.spi3;
}

export function outlookLine(p: Prediction | undefined, lang: Lang = "en"): string | null {
  if (!p) return null;
  const level = severityText(lang, p.knn.derived_class, p.knn.label);
  return DICT[lang].outlookLine(monthLabel(p.forecast_month, "short", lang), level, p.models_agree);
}

/** One story per province, worst first. Headlines are plain sentences, built only from the data shown. */
export function buildStories(climate: ClimateRow[], predictions: Prediction[], names: Record<string, string>, month: string, lang: Lang = "en"): Story[] {
  const preds = new Map(predictions.map((p) => [p.province, p]));
  return [...climate]
    .sort((a, b) => rank(b) - rank(a))
    .map((r) => {
      const name = names[r.province] ?? r.province;
      const missing = r.drought_class == null || r.spi3 == null;
      return {
        province: r.province,
        name,
        classId: missing ? null : r.drought_class,
        headline: missing ? DICT[lang].headlineNoData(name, monthLabel(month, "short", lang)) : headlineFor(name, r.drought_class!, lang),
        // statusSentence opens with "Name: Label, Month." which the headline already says.
        lead: missing ? statusSentence(name, r, month, lang) : statusSentence(name, r, month, lang).split(". ").slice(1).join(". "),
        outlook: outlookLine(preds.get(r.province), lang),
      };
    });
}

/** The front-page headline for the whole region. */
export function regionHeadline(stories: Story[], month: string, lang: Lang = "en"): string {
  const t = DICT[lang];
  const inDrought = stories.filter((s) => s.classId != null && s.classId >= 1);
  const when = monthLabel(month, "long", lang);
  if (!stories.length) return t.regionNoObs(when);
  if (!inDrought.length) return t.regionNone(when);
  if (inDrought.length === 1) return t.regionOne(inDrought[0].headline, when);
  return t.regionMany(inDrought.length, stories.length, when);
}
