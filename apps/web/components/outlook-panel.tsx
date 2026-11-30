import type { components } from "@tigaman/contracts/api";
import { FlaskConical } from "lucide-react";
import { SeverityLabel } from "@/components/severity-swatch";
import { agreementText, monthLabel, regionalOutlook, signed } from "@/lib/format";
import { cn } from "@/lib/utils";

type Prediction = components["schemas"]["PredictionData"];

/** Next-month outlook: always labelled experimental and kept apart from observed values. */
export function OutlookPanel({
  prediction,
  regional,
  className,
  children,
}: {
  prediction: Prediction | null | undefined;
  /** Every province's outlook, shown as counts when no single province is picked. */
  regional?: Prediction[];
  className?: string;
  children?: React.ReactNode;
}) {
  const region = !prediction && regional ? regionalOutlook(regional) : null;
  return (
    <section
      aria-labelledby="outlook-title"
      className={cn("rounded-md border border-dashed border-forest-2/60 bg-[#F3F6F1] p-4 lg:p-5", className)}
    >
      <div className="flex flex-wrap items-center gap-2">
        <FlaskConical aria-hidden className="size-4 text-forest-2" />
        <h2 id="outlook-title" className="text-sm font-semibold text-ink">
          {prediction || region ? `Experimental outlook for ${monthLabel((prediction?.forecast_month ?? region?.forecastMonth)!)}` : "Experimental outlook"}
        </h2>
      </div>
      <p className="mt-0.5 text-xs text-ink-muted">Research prototype. Not an official forecast; for advisories follow PAGASA.</p>
      {prediction ? (
        <>
          <dl className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <dt className="text-xs text-ink-muted">Decision Tree class</dt>
              <dd className="mt-1">
                <SeverityLabel classId={prediction.decision_tree.class} className="text-base font-medium" />
              </dd>
            </div>
            <div>
              <dt className="text-xs text-ink-muted">KNN regression</dt>
              <dd className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="num text-base font-medium text-ink">SPI-3 {signed(prediction.knn.spi3)}</span>
                <SeverityLabel classId={prediction.knn.derived_class} />
              </dd>
            </div>
          </dl>
          <p className="mt-4 border-t border-line pt-3 text-sm text-ink">
            <span className="font-medium">{prediction.models_agree ? "Models agree." : "Models disagree."}</span>{" "}
            <span className="text-ink-muted">{agreementText(prediction.models_agree)}</span>
          </p>
          {children}
        </>
      ) : region ? (
        <>
          <p className="mt-4 text-xs text-ink-muted">Provinces by expected drought level next month</p>
          <ul aria-label="Provinces by expected drought level next month" className="mt-2 grid gap-1.5 sm:grid-cols-2">
            {([0, 1, 2, 3] as const).map((c) => (
              <li key={c} className="flex items-center justify-between gap-3 text-sm">
                <SeverityLabel classId={c} />
                <span className="num font-medium text-ink">{region.counts[c]}</span>
              </li>
            ))}
            {region.counts.missing > 0 && (
              <li className="flex items-center justify-between gap-3 text-sm">
                <SeverityLabel classId={null} />
                <span className="num font-medium text-ink">{region.counts.missing}</span>
              </li>
            )}
          </ul>
          <p className="mt-4 border-t border-line pt-3 text-sm text-ink">
            <span className="font-medium">
              Models disagree in <span className="num">{region.disagree}</span> of <span className="num">{region.total}</span>{" "}
              {region.total === 1 ? "province" : "provinces"}.
            </span>{" "}
            <span className="text-ink-muted">Agreement is not a measure of confidence. Choose a province to compare both models.</span>
          </p>
        </>
      ) : (
        children ?? <p className="mt-4 text-sm text-ink-muted">Choose a province on the map or in the top bar to see its outlook.</p>
      )}
    </section>
  );
}
