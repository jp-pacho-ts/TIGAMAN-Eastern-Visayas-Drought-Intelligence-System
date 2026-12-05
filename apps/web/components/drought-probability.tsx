"use client";

import { useQuery } from "@tanstack/react-query";
import { SeverityLabel } from "@/components/severity-swatch";
import { ErrorState, Panel } from "@/components/states";
import { apiGet } from "@/lib/api";
import { monthLabel, signed } from "@/lib/format";
import { SEVERITY_CLASSES } from "@/lib/severity";
import { useLang } from "@/lib/i18n";

const pct = (v: number) => `${Math.round(v * 100)}%`;

/** Probability of each drought class next month, from rainfall already observed and 1981–2010 climatology. */
export function DroughtProbability({ province, month }: { province: string; month: string | undefined }) {
  const q = useQuery({
    queryKey: ["drought-outlook", province, month],
    enabled: !!month,
    queryFn: () => apiGet("/api/v1/predictions/outlook", { province, month }),
  });
  const { t, lang } = useLang();
  if (q.isError) return <Panel title={t.probTitle}><ErrorState error={q.error} onRetry={() => q.refetch()} /></Panel>;
  const d = q.data?.data;
  // Not shown for demonstration data: the outlook needs real observations and the trained bundle.
  if (!d || d.status === "unavailable") return null;
  const item = d.items[0];
  if (!item) return null;

  return (
    <Panel title={t.probTitle}>
      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <p className="text-sm text-ink">
            <span className="num text-2xl font-semibold">{pct(item.drought_probability)}</span>{" "}
            {t.chanceOf(monthLabel(item.forecast_month, "long", lang))}
          </p>
          {item.warning && (
            <span className="rounded-md border border-line-strong px-2 py-0.5 text-xs font-medium text-ink">
              {t.aboveWarning(pct(d.warning_cutoff))}
            </span>
          )}
        </div>
        <ul className="flex flex-col gap-2" aria-label={t.probEach}>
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
          {t.likelySpi(signed(item.spi3_p10), signed(item.spi3_p90), signed(item.spi3_median))}
        </p>
        <p className="max-w-[75ch] text-xs text-ink-muted">
          {t.probNote(monthLabel(item.forecast_month, "long", lang).split(" ")[0], pct(d.warning_cutoff))}
        </p>
      </div>
    </Panel>
  );
}
