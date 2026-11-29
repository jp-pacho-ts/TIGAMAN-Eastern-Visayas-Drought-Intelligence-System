"use client";

import { useQuery } from "@tanstack/react-query";
import { RainfallSparkline } from "@/components/charts/rainfall-sparkline";
import { DemoBadge } from "@/components/demo-badge";
import { Choropleth, ProvinceTable, useProvinceNames } from "@/components/map/choropleth";
import { OutlookPanel } from "@/components/outlook-panel";
import { ErrorState, LoadingBlock, Panel } from "@/components/states";
import { useDashboard } from "@/hooks/use-dashboard";
import { useUrlState } from "@/hooks/use-url-state";
import { apiGet } from "@/lib/api";
import { ensoLabel, monthLabel, regionalCountsText, shiftMonth, signed, statusSentence } from "@/lib/format";
import { severityFor } from "@/lib/severity";
import { cn } from "@/lib/utils";

export function DashboardView() {
  const [province, setProvince] = useUrlState("province");
  const [month] = useUrlState("month");
  const names = useProvinceNames();
  const region = useDashboard(null, month);
  const one = useDashboard(province, month);

  const d = region.data?.data;
  const shownMonth = d?.month ?? null;
  const trend = useQuery({
    queryKey: ["climate-trend", province, shownMonth],
    enabled: !!province && !!shownMonth,
    queryFn: () => apiGet("/api/v1/climate", { province, from: shiftMonth(shownMonth!, -11), to: shownMonth!, page_size: 12 }),
  });

  if (region.isPending) return <LoadingBlock label="Loading this month's drought status…" className="h-64" />;
  if (region.isError) return <ErrorState error={region.error} onRetry={() => region.refetch()} />;
  if (!d || !shownMonth) {
    return <ErrorState error={new Error("No observations have been loaded yet. An administrator can import a dataset.")} />;
  }

  const row = province ? one.data?.data.climate.find((c) => c.province === province) : undefined;
  const sev = severityFor(row?.drought_class);
  const source = (province ? one.data?.meta : region.data.meta)?.data_sources.filter((s) => s !== "mock") ?? [];

  return (
    <div className="flex flex-col gap-6">
      <h1 className="sr-only">Dashboard</h1>
      {/* Status band: observed (large) beside the experimental outlook (separate). */}
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <section aria-labelledby="observed-title" className="rounded-md border border-line bg-surface p-4 lg:p-5">
          <h2 id="observed-title" className="text-sm font-semibold text-ink">
            Observed in {monthLabel(shownMonth)}
          </h2>
          {province ? (
            <>
              <p className="mt-2 flex items-center gap-3 text-3xl font-semibold tracking-[-0.01em] text-ink lg:text-4xl">
                <span
                  aria-hidden
                  className={cn("size-7 shrink-0 rounded-[3px] border border-line-strong", sev.key === "missing" && "hatch-missing")}
                  style={sev.key === "missing" ? undefined : { backgroundColor: sev.color }}
                />
                {sev.label}
              </p>
              <p className="mt-2 max-w-[60ch] text-[15px] text-ink">
                {one.isPending ? "Loading…" : statusSentence(names[province] ?? province, row, shownMonth)}
              </p>
            </>
          ) : (
            <>
              <p className="mt-2 text-3xl font-semibold tracking-[-0.01em] text-ink lg:text-4xl">Eastern Visayas</p>
              <p className="mt-2 text-[15px] text-ink">{regionalCountsText(d.regional_summary)}.</p>
              <p className="mt-1 text-sm text-ink-muted">Pick a province on the map or in the table for its own status and outlook.</p>
            </>
          )}
          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line pt-3 text-xs text-ink-muted">
            <span>Source: {source.join(", ") || "not stated"}</span>
            {d.enso && (
              <span>
                ENSO: <span className="text-ink">{ensoLabel(d.enso.enso_phase)}</span>, ONI{" "}
                <span className="num text-ink">{signed(d.enso.oni)}</span>
              </span>
            )}
            <DemoBadge meta={region.data.meta} />
          </div>
        </section>

        {one.isError && province ? (
          <ErrorState error={one.error} onRetry={() => one.refetch()} />
        ) : (
          <OutlookPanel prediction={province ? one.data?.data.prediction : null} regional={province ? undefined : d.predictions}>
            {province && !one.isPending && !one.data?.data.prediction && (
              <p className="mt-4 text-sm text-ink-muted">No outlook has been issued from {monthLabel(shownMonth)} data.</p>
            )}
          </OutlookPanel>
        )}
      </div>

      <div className="grid gap-4 lg:grid-cols-[3fr_2fr] lg:items-stretch">
        <Choropleth
          rows={d.climate}
          selected={province}
          onSelect={setProvince}
          monthText={monthLabel(shownMonth)}
          className="h-[360px] lg:h-auto lg:min-h-[480px]"
        />
        <Panel title="Provinces" action={<span className="text-xs text-ink-muted">{monthLabel(shownMonth, "short")}</span>}>
          <p className="mb-3 text-sm text-ink">{regionalCountsText(d.regional_summary)}</p>
          <ProvinceTable
            rows={d.climate}
            names={names}
            selected={province}
            onSelect={setProvince}
            caption={`Drought status by province, ${monthLabel(shownMonth)}`}
          />
          <div className="mt-5 border-t border-line pt-4">
            {!province ? (
              <p className="text-sm text-ink-muted">Pick a province to see its 12-month rainfall trend.</p>
            ) : trend.isError ? (
              <ErrorState error={trend.error} onRetry={() => trend.refetch()} />
            ) : trend.data ? (
              <RainfallSparkline points={trend.data.data} title={`${names[province] ?? province} monthly rainfall, last 12 months`} />
            ) : (
              <p className="text-sm text-ink-muted">Loading rainfall trend…</p>
            )}
          </div>
        </Panel>
      </div>
    </div>
  );
}
