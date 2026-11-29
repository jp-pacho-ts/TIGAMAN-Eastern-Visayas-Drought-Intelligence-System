"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";
import { useState } from "react";
import { DemoBadge } from "@/components/demo-badge";
import { Choropleth, ProvinceTable, useProvinceNames } from "@/components/map/choropleth";
import { PageHeader } from "@/components/page-header";
import { SeverityLabel } from "@/components/severity-swatch";
import { EmptyState, ErrorState, LoadingBlock, Panel } from "@/components/states";
import { useDashboard } from "@/hooks/use-dashboard";
import { useUrlState } from "@/hooks/use-url-state";
import { ensoLabel, monthLabel, regionalCountsText, signed, statusSentence } from "@/lib/format";
import { MISSING, SEVERITY_CLASSES, severityFor } from "@/lib/severity";
import { cn } from "@/lib/utils";

const ALL = [...SEVERITY_CLASSES, MISSING].map((s) => s.key);

export function MonitoringView() {
  const [province, setProvince] = useUrlState("province");
  const [month, setMonth] = useUrlState("month");
  const [shown, setShown] = useState<string[]>(ALL);
  const names = useProvinceNames();
  const q = useDashboard(null, month);

  const header = <PageHeader title="Monitoring" purpose="Drought class for every province in a month, from SPI-3. Pick a province for its detail." />;
  if (q.isPending) return <>{header}<LoadingBlock label="Loading the map data…" className="h-96" /></>;
  if (q.isError) return <>{header}<ErrorState error={q.error} onRetry={() => q.refetch()} /></>;
  const d = q.data.data;
  if (!d.month) return <>{header}<EmptyState title="No observations yet">An administrator can import a dataset.</EmptyState></>;

  const months = d.available_months; // newest first
  const i = months.indexOf(d.month);
  const visible = d.climate.filter((r) => shown.includes(severityFor(r.drought_class).key));
  const dimmed = d.climate.filter((r) => !visible.includes(r)).map((r) => r.province);
  const row = province ? d.climate.find((r) => r.province === province) : undefined;
  const toggle = (k: string) => setShown((s) => (s.includes(k) ? s.filter((x) => x !== k) : [...s, k]));

  return (
    <>
      {header}
      <div className="mb-4 flex flex-wrap items-center gap-x-6 gap-y-3">
        <div className="flex items-center gap-1" role="group" aria-label="Month">
          <button
            type="button"
            aria-label="Previous month"
            disabled={i >= months.length - 1}
            onClick={() => setMonth(months[i + 1])}
            className="grid size-9 place-items-center rounded-md border border-line bg-surface hover:bg-muted disabled:opacity-40"
          >
            <ChevronLeft aria-hidden className="size-4" />
          </button>
          <p className="num min-w-32 text-center text-sm font-medium text-ink" aria-live="polite">
            {monthLabel(d.month, "short")}
          </p>
          <button
            type="button"
            aria-label="Next month"
            disabled={i <= 0}
            onClick={() => setMonth(months[i - 1])}
            className="grid size-9 place-items-center rounded-md border border-line bg-surface hover:bg-muted disabled:opacity-40"
          >
            <ChevronRight aria-hidden className="size-4" />
          </button>
        </div>
        <fieldset className="flex flex-wrap items-center gap-1.5">
          <legend className="sr-only">Show drought classes</legend>
          {[...SEVERITY_CLASSES, MISSING].map((s) => {
            const on = shown.includes(s.key);
            return (
              <button
                key={s.key}
                type="button"
                aria-pressed={on}
                onClick={() => toggle(s.key)}
                className={cn(
                  "rounded-md border px-2 py-1 transition-colors",
                  on ? "border-line-strong/60 bg-surface" : "border-line bg-transparent opacity-55",
                )}
              >
                <SeverityLabel classId={s.id} className="text-xs" />
              </button>
            );
          })}
        </fieldset>
        <DemoBadge meta={q.data.meta} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_360px]">
        <Choropleth
          rows={d.climate}
          dimmed={dimmed}
          legend={false}
          selected={province}
          onSelect={setProvince}
          monthText={monthLabel(d.month)}
          className="h-[420px] lg:h-[620px]"
        />
        <div className="flex flex-col gap-4">
          <Panel title={province ? names[province] ?? province : "Selected province"}>
            {province ? (
              <>
                <SeverityLabel classId={row?.drought_class} className="text-lg font-semibold" />
                <p className="mt-2 text-sm text-ink">{statusSentence(names[province] ?? province, row, d.month)}</p>
                {row && (
                  <dl className="mt-3 grid grid-cols-2 gap-3 border-t border-line pt-3 text-sm">
                    <div>
                      <dt className="text-xs text-ink-muted">SPI-3</dt>
                      <dd className="num text-ink">{row.spi3 == null ? "No data" : signed(row.spi3)}</dd>
                    </div>
                    <div>
                      <dt className="text-xs text-ink-muted">Rainfall</dt>
                      <dd className="num text-ink">{row.rainfall_mm == null ? "No data" : `${Math.round(row.rainfall_mm)} mm`}</dd>
                    </div>
                    <div className="col-span-2">
                      <dt className="text-xs text-ink-muted">Source</dt>
                      <dd className="text-ink">{row.data_source}</dd>
                    </div>
                  </dl>
                )}
              </>
            ) : (
              <p className="text-sm text-ink-muted">Click or tab to a province on the map, or pick one in the table.</p>
            )}
            {d.enso && (
              <p className="mt-3 border-t border-line pt-3 text-xs text-ink-muted">
                ENSO this month: <span className="text-ink">{ensoLabel(d.enso.enso_phase)}</span>, ONI <span className="num text-ink">{signed(d.enso.oni)}</span>
              </p>
            )}
          </Panel>
          <Panel title="All provinces">
            <p className="mb-2 text-sm text-ink">{regionalCountsText(d.regional_summary)}</p>
            {visible.length ? (
              <ProvinceTable rows={visible} names={names} selected={province} onSelect={setProvince} caption={`Drought status by province, ${monthLabel(d.month)}`} />
            ) : (
              <EmptyState title="No provinces match these filters">Turn a drought class back on to see its provinces.</EmptyState>
            )}
          </Panel>
        </div>
      </div>
    </>
  );
}
