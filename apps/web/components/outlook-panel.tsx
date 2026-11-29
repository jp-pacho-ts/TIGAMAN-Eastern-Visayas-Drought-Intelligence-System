import type { components } from "@tigaman/contracts/api";
import { FlaskConical } from "lucide-react";
import { SeverityLabel } from "@/components/severity-swatch";
import { agreementText, monthLabel, signed } from "@/lib/format";
import { cn } from "@/lib/utils";

type Prediction = components["schemas"]["PredictionData"];

/** Next-month outlook: always labelled experimental and kept apart from observed values. */
export function OutlookPanel({ prediction, className, children }: { prediction: Prediction | null | undefined; className?: string; children?: React.ReactNode }) {
  return (
    <section
      aria-labelledby="outlook-title"
      className={cn("rounded-md border border-dashed border-forest-2/60 bg-[#F0F3EE] p-4 lg:p-5", className)}
    >
      <div className="flex flex-wrap items-center gap-2">
        <FlaskConical aria-hidden className="size-4 text-forest-2" />
        <h2 id="outlook-title" className="text-sm font-semibold text-ink">
          {prediction ? `Experimental outlook for ${monthLabel(prediction.forecast_month)}` : "Experimental outlook"}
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
      ) : (
        children ?? <p className="mt-4 text-sm text-ink-muted">Pick a province to see its experimental outlook.</p>
      )}
    </section>
  );
}
