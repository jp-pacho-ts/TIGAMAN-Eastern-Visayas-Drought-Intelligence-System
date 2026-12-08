import type { components } from "@tigaman/contracts/api";
"use client";

import { useQuery } from "@tanstack/react-query";
import { FlaskConical, TriangleAlert } from "lucide-react";
import { apiGet } from "@/lib/api";
import { SeverityLabel } from "@/components/severity-swatch";
import { monthLabel, regionalOutlook, shiftMonth, signed } from "@/lib/format";
import { useLang } from "@/lib/i18n";
import { cn } from "@/lib/utils";

type Prediction = components["schemas"]["PredictionData"];

/** Next-month outlook: always labelled experimental and kept apart from observed values. */
export function OutlookPanel({
  prediction,
  regional,
  className,
  children,
  oni,
}: {
  prediction: Prediction | null | undefined;
  /** Latest ONI; at 1.5 or above the El Niño caveat is shown. */
  oni?: number | null;
  /** Every province's outlook, shown as counts when no single province is picked. */
  regional?: Prediction[];
  className?: string;
  children?: React.ReactNode;
}) {
  const region = !prediction && regional ? regionalOutlook(regional) : null;
  const { t, lang } = useLang();
  return (
    <section
      aria-labelledby="outlook-title"
      className={cn("rounded-md border border-dashed border-forest-2/60 bg-tint p-4 lg:p-5", className)}
    >
      <div className="flex flex-wrap items-center gap-2">
        <FlaskConical aria-hidden className="size-4 text-forest-2" />
        <h2 id="outlook-title" className="text-sm font-semibold text-ink">
          {prediction || region ? t.outlookTitleFor(monthLabel((prediction?.forecast_month ?? region?.forecastMonth)!, "long", lang)) : t.outlookTitle}
        </h2>
      </div>
      <p className="mt-0.5 text-xs text-ink-muted">{t.researchNote}</p>
      <ElNinoWarning oni={oni} className="mt-3" />
      {prediction ? (
        <>
          <dl className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <dt className="text-xs text-ink-muted">{t.dtClass}</dt>
              <dd className="mt-1">
                <SeverityLabel classId={prediction.decision_tree.class} className="text-base font-medium" />
              </dd>
            </div>
            <div>
              <dt className="text-xs text-ink-muted">{t.knnReg}</dt>
              <dd className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="num text-base font-medium text-ink">SPI-3 {signed(prediction.knn.spi3)}</span>
                <SeverityLabel classId={prediction.knn.derived_class} />
              </dd>
            </div>
          </dl>
          <p className="mt-4 border-t border-line pt-3 text-sm text-ink">
            <span className="font-medium">{prediction.models_agree ? t.modelsAgree : t.modelsDisagree}</span>{" "}
            <span className="text-ink-muted">{prediction.models_agree ? t.agreeText : t.disagreeText}</span>
          </p>
          {children}
        </>
      ) : region ? (
        <>
          <p className="mt-4 text-xs text-ink-muted">{t.byExpectedLevel}</p>
          <ul aria-label={t.byExpectedLevel} className="mt-2 grid gap-1.5 sm:grid-cols-2">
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
            <span className="font-medium">{t.regionDisagree(region.disagree, region.total)}</span>{" "}
            <span className="text-ink-muted">{t.compareHint}</span>
          </p>
        </>
      ) : (
        children ?? <p className="mt-4 text-sm text-ink-muted">{t.chooseProvince}</p>
      )}
    </section>
  );
}

/**
 * Leave-one-El-Niño-out test (ml/reports/enso_holdout_report.md): in strong El Niño years both models
 * under-predicted severity and did no better than "same as this month". Shown from ONI 1.5 (strong).
 */
export function ElNinoWarning({ oni, className }: { oni: number | null | undefined; className?: string }) {
  const { t } = useLang();
  if (oni == null || oni < 1.5) return null;
  return (
    <div role="note" className={cn("flex gap-2 rounded-md border border-severity-moderate/60 bg-severity-moderate/10 p-3 text-sm text-ink", className)}>
      <TriangleAlert aria-hidden className="mt-0.5 size-4 shrink-0 text-severity-moderate" />
      <p>
        <span className="font-semibold">{t.elNinoTitle(signed(oni))}.</span> {t.elNinoBody}
      </p>
    </div>
  );
}

/** Latest published ONI at or before `month`. CPC publishes ONI after the month ends, so the same month is often missing. */
export function useLatestOni(month: string | null | undefined): number | null {
  const q = useQuery({
    queryKey: ["enso-latest", month],
    enabled: !!month,
    queryFn: () => apiGet("/api/v1/enso", { from: shiftMonth(month!, -6), to: month! }),
  });
  return q.data?.data.at(-1)?.oni ?? null;
}
