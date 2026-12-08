"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { useState } from "react";
import { SeriesChart } from "@/components/charts/series-chart";
import { DemoBadge } from "@/components/demo-badge";
import { useProvinceNames } from "@/components/map/choropleth";
import { PageHeader } from "@/components/page-header";
import { SeverityLabel } from "@/components/severity-swatch";
import { EmptyState, ErrorState, LoadingBlock, Panel } from "@/components/states";
import { useDashboard } from "@/hooks/use-dashboard";
import { useUrlState } from "@/hooks/use-url-state";
import { apiGet } from "@/lib/api";
import { type ClimateRow, ensoLabel, monthLabel, shiftMonth, signed } from "@/lib/format";
import { MISSING, SEVERITY_CLASSES, severityFor } from "@/lib/severity";

const PAGE_SIZE = 20;
const SPI_REFS = [
  { y: -1, label: "Moderate" },
  { y: -1.5, label: "Severe" },
  { y: -2, label: "Extreme" },
];
const ORDER = [...SEVERITY_CLASSES, MISSING];

function MonthSelect({ label, value, months, onChange }: { label: string; value: string; months: string[]; onChange: (v: string) => void }) {
  return (
    <label className="flex flex-col gap-1 text-xs text-ink-muted">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="num h-9 rounded-md border border-line bg-surface px-2 text-sm text-ink"
      >
        {months.map((m) => (
          <option key={m} value={m}>
            {monthLabel(m, "short")}
          </option>
        ))}
      </select>
    </label>
  );
}

/** Months per class, per province, in the range: distribution and frequency, no averaged SPI-3. */
function Distribution({ rows, names }: { rows: ClimateRow[]; names: Record<string, string> }) {
  const byProv = Object.groupBy(rows, (r) => r.province);
  const total = rows.length;
  const counts = ORDER.map((s) => ({ s, n: rows.filter((r) => severityFor(r.drought_class).key === s.key).length }));
  const max = Math.max(1, ...counts.map((c) => c.n));
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <figure>
        <figcaption className="mb-3 text-xs text-ink-muted">Province-months in each class ({total} in range)</figcaption>
        <ul className="flex flex-col gap-2">
          {counts.map(({ s, n }) => (
            <li key={s.key} className="grid grid-cols-[150px_1fr_40px] items-center gap-3">
              <SeverityLabel classId={s.id} className="text-xs" />
              <span className="h-3.5 rounded-r-[4px]" style={{ width: `${(n / max) * 100}%`, minWidth: n ? 2 : 0, background: s.key === "missing" ? undefined : s.color }} >
                {s.key === "missing" && n > 0 && <span className="hatch-missing block size-full rounded-r-[4px]" />}
              </span>
              <span className="num text-right text-sm text-ink">{n}</span>
            </li>
          ))}
        </ul>
      </figure>
      <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label="Drought frequency table, scrolls sideways on small screens">
        <table className="w-full min-w-[420px] text-sm">
          <caption className="mb-3 text-left text-xs text-ink-muted">How often each province was in moderate drought or worse</caption>
          <thead>
            <tr className="border-b border-line text-left text-xs text-ink-muted">
              <th scope="col" className="py-2 pr-2 font-medium">Province</th>
              <th scope="col" className="py-2 pr-2 text-right font-medium">Months</th>
              <th scope="col" className="py-2 pr-2 text-right font-medium">Moderate+</th>
              <th scope="col" className="py-2 text-right font-medium">No data</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(byProv)
              .sort(([a], [b]) => (names[a] ?? a).localeCompare(names[b] ?? b))
              .map(([code, rs = []]) => {
                const bad = rs.filter((r) => (r.drought_class ?? -1) >= 1).length;
                const miss = rs.filter((r) => r.drought_class == null).length;
                return (
                  <tr key={code} className="border-b border-line last:border-0">
                    <th scope="row" className="py-2 pr-2 text-left font-normal">{names[code] ?? code}</th>
                    <td className="num py-2 pr-2 text-right">{rs.length}</td>
                    <td className="num whitespace-nowrap py-2 pr-2 text-right">{bad} <span className="text-ink-muted">({Math.round((bad / rs.length) * 100)}%)</span></td>
                    <td className="num py-2 text-right">{miss}</td>
                  </tr>
                );
              })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function AnalyticsView() {
  const [province] = useUrlState("province");
  const [fromQ, setFrom] = useUrlState("from");
  const [toQ, setTo] = useUrlState("to");
  const [page, setPage] = useState(1);
  const names = useProvinceNames();
  const latest = useDashboard(null, null);
  const months = latest.data?.data.available_months ?? [];
  const to = toQ ?? months[0];
  const from = fromQ ?? (to ? shiftMonth(to, -23) : undefined);
  const ready = !!from && !!to;

  const climate = useQuery({
    queryKey: ["climate-range", from, to],
    enabled: ready,
    queryFn: () => apiGet("/api/v1/climate", { from: from!, to: to!, page_size: 500 }),
  });
  const enso = useQuery({ queryKey: ["enso", from, to], enabled: ready, queryFn: () => apiGet("/api/v1/enso", { from: from!, to: to! }) });
  const records = useQuery({
    queryKey: ["climate-records", province, from, to, page],
    enabled: ready,
    queryFn: () => apiGet("/api/v1/climate", { province, from: from!, to: to!, page, page_size: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  });

  const header = <PageHeader title="Analytics" purpose="Rainfall, SPI-3 and ENSO (ONI) over time, and how often each province was in drought." />;
  if (latest.isPending) return <>{header}<LoadingBlock label="Loading available months…" className="h-48" /></>;
  if (latest.isError) return <>{header}<ErrorState error={latest.error} onRetry={() => latest.refetch()} /></>;
  if (!months.length || !ready) return <>{header}<EmptyState title="No observations yet">An administrator can import a dataset.</EmptyState></>;

  const all = climate.data?.data ?? [];
  const mine = province ? all.filter((r) => r.province === province) : [];
  const sorted = [...months].reverse();
  const exportHref = `/api/v1/reports/export?${new URLSearchParams({ type: "climate", from, to, ...(province ? { province } : {}) })}`;
  const pages = records.data ? Math.max(1, Math.ceil(records.data.meta.total / PAGE_SIZE)) : 1;
  const resetTo = (fn: (v: string) => void) => (v: string) => {
    fn(v);
    setPage(1);
  };

  return (
    <>
      {header}
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <MonthSelect label="From" value={from} months={sorted.filter((m) => m <= to)} onChange={resetTo(setFrom)} />
        <MonthSelect label="To" value={to} months={sorted.filter((m) => m >= from)} onChange={resetTo(setTo)} />
        <p className="pb-2 text-sm text-ink-muted">{province ? names[province] ?? province : "All provinces"}</p>
        <a href={exportHref} className="ml-auto inline-flex h-9 items-center gap-2 rounded-md border border-line bg-surface px-3 text-sm text-ink hover:bg-muted">
          <Download aria-hidden className="size-4" />
          Export climate CSV
        </a>
        <DemoBadge meta={climate.data?.meta} />
      </div>

      {climate.isError ? (
        <ErrorState error={climate.error} onRetry={() => climate.refetch()} />
      ) : !climate.data ? (
        <LoadingBlock label="Loading climate records…" className="h-72" />
      ) : (
        <div className="flex flex-col gap-4">
          {province ? (
            <div className="grid gap-4 xl:grid-cols-2">
              <Panel title={`Monthly rainfall, ${names[province] ?? province}`}>
                <SeriesChart
                  title="Monthly rainfall in millimetres"
                  unit="mm"
                  domain={[0, "auto"]}
                  format={(v) => String(Math.round(v))}
                  points={mine.map((r) => ({ month: r.observation_month, value: r.rainfall_mm }))}
                />
              </Panel>
              <Panel title={`SPI-3, ${names[province] ?? province}`}>
                <SeriesChart title="SPI-3 with drought thresholds" refs={SPI_REFS} domain={[-3, 3]} format={(v) => signed(v, 1)} ticks={[-3, -2, -1, 0, 1, 2, 3]} points={mine.map((r) => ({ month: r.observation_month, value: r.spi3 }))} />
              </Panel>
            </div>
          ) : (
            <Panel title="SPI-3 by province">
              <p className="mb-3 text-sm text-ink-muted">Same scale in every panel. The grey line marks −1.0: below it is moderate drought or worse. Choose a province for its rainfall.</p>
              <div className="grid gap-x-6 gap-y-4 sm:grid-cols-2 xl:grid-cols-3">
                {Object.entries(Object.groupBy(all, (r) => r.province))
                  .sort(([a], [b]) => (names[a] ?? a).localeCompare(names[b] ?? b))
                  .map(([code, rs = []]) => (
                    <figure key={code}>
                      <figcaption className="text-xs font-medium text-ink">{names[code] ?? code}</figcaption>
                      <SeriesChart height={130} domain={[-3, 3]} ticks={[-2, 0, 2]} title={`SPI-3, ${names[code] ?? code}`} refs={[{ y: -1, label: "" }]} points={rs.map((r) => ({ month: r.observation_month, value: r.spi3 }))} />
                    </figure>
                  ))}
              </div>
            </Panel>
          )}

          <Panel title="ENSO: Oceanic Niño Index (ONI)">
            {enso.isError ? (
              <ErrorState error={enso.error} onRetry={() => enso.refetch()} />
            ) : !enso.data ? (
              <p className="text-sm text-ink-muted">Loading ONI…</p>
            ) : (
              <>
                <p className="mb-2 text-sm text-ink-muted">
                  ONI at or above +0.5 is El Niño; at or below −0.5 is La Niña.
                  {enso.data.data.length > 0 && (
                    <> Latest: {ensoLabel(enso.data.data[enso.data.data.length - 1].enso_phase)}, ONI <span className="num text-ink">{signed(enso.data.data[enso.data.data.length - 1].oni)}</span>.</>
                  )}
                </p>
                <SeriesChart
                  title="Oceanic Niño Index"
                  height={180}
                  domain={[-2.5, 2.5]}
                  ticks={[-2, -1, 0, 1, 2]}
                  format={(v) => (v === 0 ? "0" : signed(v, 1))}
                  refs={[{ y: 0.5, label: "El Niño" }, { y: -0.5, label: "La Niña" }]}
                  points={enso.data.data.map((e) => ({ month: e.month, value: e.oni }))}
                />
              </>
            )}
          </Panel>

          <Panel title="Drought frequency">
            <Distribution rows={province ? mine : all} names={names} />
          </Panel>

          <Panel title="Records" action={<span className="num text-xs text-ink-muted">{records.data?.meta.total ?? 0} rows</span>}>
            {records.isError ? (
              <ErrorState error={records.error} onRetry={() => records.refetch()} />
            ) : !records.data ? (
              <p className="text-sm text-ink-muted">Loading records…</p>
            ) : records.data.data.length === 0 ? (
              <EmptyState title="No records in this range">Widen the date range.</EmptyState>
            ) : (
              <>
                <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label="Climate records table, scrolls sideways on small screens">
                  <table className="w-full min-w-[520px] text-sm">
                    <caption className="sr-only">Climate records</caption>
                    <thead>
                      <tr className="border-b border-line text-left text-xs text-ink-muted">
                        <th scope="col" className="py-2 pr-3 font-medium">Month</th>
                        <th scope="col" className="py-2 pr-3 font-medium">Province</th>
                        <th scope="col" className="py-2 pr-3 text-right font-medium">Rain (mm)</th>
                        <th scope="col" className="py-2 pr-3 text-right font-medium">SPI-3</th>
                        <th scope="col" className="py-2 pr-3 font-medium">Status</th>
                        <th scope="col" className="hidden py-2 font-medium md:table-cell">Source</th>
                      </tr>
                    </thead>
                    <tbody className={records.isPlaceholderData ? "opacity-60" : undefined}>
                      {records.data.data.map((r) => (
                        <tr key={r.province + r.observation_month} className="border-b border-line last:border-0">
                          <td className="num whitespace-nowrap py-2 pr-3">{monthLabel(r.observation_month, "short")}</td>
                          <td className="py-2 pr-3">{names[r.province] ?? r.province}</td>
                          <td className="num py-2 pr-3 text-right">{r.rainfall_mm == null ? "–" : r.rainfall_mm.toFixed(1)}</td>
                          <td className="num py-2 pr-3 text-right">{r.spi3 == null ? "–" : signed(r.spi3)}</td>
                          <td className="py-2 pr-3"><SeverityLabel classId={r.drought_class} /></td>
                          <td className="hidden py-2 text-xs text-ink-muted md:table-cell">{r.data_source}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <nav aria-label="Records pages" className="mt-3 flex items-center justify-end gap-2 text-sm">
                  <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded-md border border-line px-3 py-1.5 hover:bg-muted disabled:opacity-40">
                    Previous
                  </button>
                  <span className="num text-ink-muted">
                    Page {page} of {pages}
                  </span>
                  <button type="button" disabled={page >= pages || records.isPlaceholderData} onClick={() => setPage((p) => p + 1)} className="rounded-md border border-line px-3 py-1.5 hover:bg-muted disabled:opacity-40">
                    Next
                  </button>
                </nav>
              </>
            )}
          </Panel>
        </div>
      )}
    </>
  );
}
