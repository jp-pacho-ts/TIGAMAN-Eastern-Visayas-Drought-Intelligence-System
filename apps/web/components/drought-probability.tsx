"use client";

import { useQuery } from "@tanstack/react-query";
import { SeverityLabel } from "@/components/severity-swatch";
import { ErrorState, Panel } from "@/components/states";
import { apiGet } from "@/lib/api";
import { monthLabel, signed } from "@/lib/format";
import { SEVERITY_CLASSES } from "@/lib/severity";

const pct = (v: number) => `${Math.round(v * 100)}%`;

/** Probability of each drought class next month, from rainfall already observed and 1981–2010 climatology. */
export function DroughtProbability({ province, month }: { province: string; month: string | undefined }) {
  const q = useQuery({
    queryKey: ["drought-outlook", province, month],
    enabled: !!month,
    queryFn: () => apiGet("/api/v1/predictions/outlook", { province, month }),
  });
  if (q.isError) return <Panel title="Drought probability"><ErrorState error={q.error} onRetry={() => q.refetch()} /></Panel>;
  const d = q.data?.data;
  // Not shown for demonstration data: the outlook needs real observations and the trained bundle.
  if (!d || d.status === "unavailable") return null;
  const item = d.items[0];
  if (!item) return null;

  return (
    <Panel title="Drought probability">
      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <p className="text-sm text-ink">
            <span className="num text-2xl font-semibold">{pct(item.drought_probability)}</span> chance of drought (SPI-3 at or
            below −1) in {monthLabel(item.forecast_month)}
          </p>
          {item.warning && (
            <span className="rounded-md border border-line-strong px-2 py-0.5 text-xs font-medium text-ink">
              Above the {pct(d.warning_cutoff)} warning level
            </span>
          )}
        </div>
        <ul className="flex flex-col gap-2" aria-label="Probability of each class">
          {SEVERITY_CLASSES.map((c, i) => (
            <li key={c.key} className="grid grid-cols-[10rem_1fr_3rem] items-center gap-3">
              <SeverityLabel classId={c.id} />
              <span className="h-2 rounded-sm bg-line" aria-hidden>
                <span className="block h-2 rounded-sm" style={{ width: pct(item.class_probabilities[i]), backgroundColor: c.color }} />
              </span>
              <span className="num text-right text-sm text-ink">{pct(item.class_probabilities[i])}</span>
            </li>
          ))}
        </ul>
        <p className="text-sm text-ink">
          Likely SPI-3: <span className="num">{signed(item.spi3_p10)}</span> to <span className="num">{signed(item.spi3_p90)}</span>{" "}
          (median <span className="num">{signed(item.spi3_median)}</span>), the middle 80% of outcomes.
        </p>
        <p className="max-w-[75ch] text-xs text-ink-muted">
          Uses the rain already measured in the last two months and the 1981–2010 rainfall record for{" "}
          {monthLabel(item.forecast_month, "short").split(" ")[0]}. It does not use a rainfall forecast or ENSO, which the two
          models do, so the two can differ. Tested on 2021–2025, it caught 12 of 14 drought months at the {pct(d.warning_cutoff)}{" "}
          level, with fewer false alarms than either model.
        </p>
      </div>
    </Panel>
  );
}
