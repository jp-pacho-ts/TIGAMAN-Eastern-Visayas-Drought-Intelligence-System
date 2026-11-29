import type { components } from "@tigaman/contracts/api";
import { type ClimateRow, monthLabel, statusSentence } from "./format";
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

const HEADLINE: Record<number, string> = {
  1: "in moderate drought",
  2: "in severe drought",
  3: "in extreme drought",
};

function headlineFor(name: string, cls: number): string {
  return cls === 0 ? `No drought in ${name}` : `${name} ${HEADLINE[cls] ?? severityFor(cls).label.toLowerCase()}`;
}

/** Worst first: higher class, then lower SPI-3. Missing data sorts last, never as "no drought". */
function rank(r: ClimateRow | undefined): number {
  if (!r || r.drought_class == null || r.spi3 == null) return -100;
  return r.drought_class * 10 - r.spi3;
}

export function outlookLine(p: Prediction | undefined): string | null {
  if (!p) return null;
  const base = `Next month (${monthLabel(p.forecast_month, "short")}, experimental): ${p.knn.label.toLowerCase()} expected`;
  return p.models_agree ? `${base}.` : `${base}; the two models disagree.`;
}

/** One story per province, worst first. Headlines are plain sentences, built only from the data shown. */
export function buildStories(climate: ClimateRow[], predictions: Prediction[], names: Record<string, string>, month: string): Story[] {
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
        headline: missing ? `${name}: no data for ${monthLabel(month, "short")}` : headlineFor(name, r.drought_class!),
        // statusSentence opens with "Name: Label, Month." which the headline already says.
        lead: missing ? statusSentence(name, r, month) : statusSentence(name, r, month).split(". ").slice(1).join(". "),
        outlook: outlookLine(preds.get(r.province)),
      };
    });
}

/** The front-page headline for the whole region. */
export function regionHeadline(stories: Story[], month: string): string {
  const inDrought = stories.filter((s) => s.classId != null && s.classId >= 1);
  const when = monthLabel(month);
  if (!stories.length) return `No observations for ${when}`;
  if (!inDrought.length) return `No province in drought in ${when}`;
  if (inDrought.length === 1) return `${inDrought[0].headline}, ${when}`;
  return `${inDrought.length} of ${stories.length} provinces in drought in ${when}`;
}
