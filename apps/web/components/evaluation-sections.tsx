import type { components } from "@tigaman/contracts/api";
import { Hourglass } from "lucide-react";

type Evaluation = components["schemas"]["EvaluationData"];

const pct = (v: number | null | undefined) => (v == null ? null : `${(v * 100).toFixed(1)}%`);
const num = (v: number | null | undefined) => (v == null ? null : v.toFixed(3));
type Metric = readonly [
  name: string,
  desc: string,
  value: (e: Evaluation) => number | null | undefined,
  format: typeof pct,
];

const SECTIONS: readonly {
  title: string;
  what: string;
  metrics: readonly Metric[];
}[] = [
  {
    title: "Decision Tree classification",
    what: "Predicts next month's drought class (0–3) directly.",
    metrics: [
      ["Accuracy", "Share of test months given the correct class", (e) => e.decision_tree?.accuracy, pct],
      ["Macro F1", "Balance of precision and recall, averaged over the four classes", (e) => e.decision_tree?.macro_f1, num],
      ["Drought recall", "Share of observed drought months (class 1–3) flagged as drought", (e) => e.decision_tree?.drought_recall, pct],
    ],
  },
  {
    title: "KNN regression",
    what: "Predicts next month's SPI-3 value; the class is derived from the shared thresholds.",
    metrics: [
      ["RMSE", "Typical size of the SPI-3 error, penalising large misses", (e) => e.knn?.regression.rmse, num],
      ["MAE", "Average absolute SPI-3 error", (e) => e.knn?.regression.mae, num],
      ["Derived-class macro F1", "Macro F1 of the class derived from the predicted SPI-3", (e) => e.knn?.derived_class.macro_f1, num],
      ["Drought recall", "Share of observed drought months flagged by the derived class", (e) => e.knn?.derived_class.drought_recall, pct],
    ],
  },
];

/** Test-set metrics from the reviewed model bundle, or the awaiting state when none exist. */
export function EvaluationSections({ evaluation }: { evaluation: Evaluation }) {
  const awaiting = evaluation.status === "unavailable";
  return (
    <div className="space-y-6">
      {!awaiting && (
        <p className="rounded-md border border-line bg-surface p-4 text-sm text-ink-muted">
          Held-out test period {evaluation.test_period?.join(" to ")}, {evaluation.n_test} province-months. Few
          drought months occur in it, so these figures are uncertain. The models agree on{" "}
          {pct(evaluation.models_agree_rate)} of test months. This is a research prototype, not an official
          PAGASA forecast.
        </p>
      )}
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
              {s.metrics.map(([name, desc, value, format]) => (
                <div key={name} className="grid grid-cols-[1fr_auto] gap-x-4 py-3">
                  <dt className="text-sm font-medium text-ink">{name}</dt>
                  <dd className="row-span-2 self-center text-sm tabular-nums text-ink">
                    {format(value(evaluation)) ?? <span className="text-ink-muted">Not yet measured</span>}
                  </dd>
                  <dd className="text-xs text-ink-muted">{desc}</dd>
                </div>
              ))}
            </dl>
          </section>
        ))}
      </div>
      {!awaiting && evaluation.baselines.length > 0 && (
        <section aria-labelledby="baselines" className="rounded-md border border-line bg-surface p-5">
          <h2 id="baselines" className="text-base font-semibold text-ink">
            Simple baselines on the same test set
          </h2>
          <p className="mt-1 text-sm text-ink-muted">
            Persistence repeats this month&apos;s SPI-3; climatology predicts the long-term average. A model is only
            useful if it beats these.
          </p>
          <table className="mt-4 w-full text-left text-sm">
            <thead className="text-xs text-ink-muted">
              <tr>
                <th className="py-2 font-medium">Baseline</th>
                <th className="py-2 font-medium">Macro F1</th>
                <th className="py-2 font-medium">Drought recall</th>
                <th className="py-2 font-medium">RMSE</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line border-t border-line tabular-nums">
              {evaluation.baselines.map((b) => (
                <tr key={b.name}>
                  <td className="py-2 capitalize text-ink">{b.name}</td>
                  <td className="py-2">{num(b.macro_f1)}</td>
                  <td className="py-2">{pct(b.drought_recall)}</td>
                  <td className="py-2">{num(b.rmse) ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}
