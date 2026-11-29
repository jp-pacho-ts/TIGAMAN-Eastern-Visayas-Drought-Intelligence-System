import type { components } from "@tigaman/contracts/api";
import { Hourglass } from "lucide-react";

type Evaluation = components["schemas"]["EvaluationData"];

const SECTIONS = [
  {
    title: "Decision Tree classification",
    what: "Predicts next month's drought class (0–3) directly.",
    metrics: [
      ["Accuracy", "Share of test months given the correct class"],
      ["Macro F1", "Balance of precision and recall, averaged over the four classes"],
      ["Confusion matrix", "Which classes the model mixes up"],
    ],
  },
  {
    title: "KNN regression",
    what: "Predicts next month's SPI-3 value; the class is derived from the shared thresholds.",
    metrics: [
      ["RMSE", "Typical size of the SPI-3 error, penalising large misses"],
      ["MAE", "Average absolute SPI-3 error"],
      ["Derived-class accuracy", "How often the derived class matches the observed class"],
    ],
  },
] as const;

/** Lists the metrics that will be reported. No numbers until real results exist. */
export function EvaluationSections({ evaluation }: { evaluation: Evaluation }) {
  const awaiting = evaluation.status === "unavailable";
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {SECTIONS.map((s) => (
        <section key={s.title} aria-labelledby={s.title} className="rounded-md border border-line bg-surface p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <h2 id={s.title} className="text-base font-semibold text-ink">
              {s.title}
            </h2>
            {awaiting && (
              <span className="inline-flex items-center gap-1.5 rounded-md border border-dashed border-line-strong px-2 py-0.5 text-xs font-medium text-ink">
                <Hourglass aria-hidden className="size-3.5" />
                Awaiting evaluation
              </span>
            )}
          </div>
          <p className="mt-1 text-sm text-ink-muted">{s.what}</p>
          <dl className="mt-4 divide-y divide-line border-t border-line">
            {s.metrics.map(([name, desc]) => (
              <div key={name} className="grid grid-cols-[1fr_auto] gap-x-4 py-3">
                <dt className="text-sm font-medium text-ink">{name}</dt>
                <dd className="row-span-2 self-center text-sm text-ink-muted">Not yet measured</dd>
                <dd className="text-xs text-ink-muted">{desc}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </div>
  );
}
