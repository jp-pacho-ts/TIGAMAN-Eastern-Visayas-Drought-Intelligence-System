"use client";

import { Download, Printer } from "lucide-react";
import { useState } from "react";
import { DemoBadge } from "@/components/demo-badge";
import { ProvinceTable, useProvinceNames } from "@/components/map/choropleth";
import { PageHeader } from "@/components/page-header";
import { EmptyState, ErrorState, LoadingBlock, Panel } from "@/components/states";
import { useDashboard } from "@/hooks/use-dashboard";
import { useUrlState } from "@/hooks/use-url-state";
import { ensoLabel, monthLabel, regionalCountsText, shiftMonth, signed } from "@/lib/format";

const TYPES = [
  { type: "climate", title: "Climate records", what: "Monthly rainfall, SPI-3 and drought class per province." },
  { type: "predictions", title: "Predictions", what: "Experimental outlooks from both models, with issue date and data cutoff." },
  { type: "summary", title: "Summary", what: "Count of provinces in each drought class per month." },
] as const;

const field = "num h-9 rounded-md border border-line bg-surface px-2 text-sm text-ink";

function ExportForm({ type, title, what, months, provinces }: (typeof TYPES)[number] & { months: string[]; provinces: [string, string][] }) {
  const [to, setTo] = useState(months[months.length - 1]);
  const [from, setFrom] = useState(months[Math.max(0, months.length - 12)]);
  return (
    <form action="/api/v1/reports/export" method="get" className="flex flex-col gap-3 rounded-md border border-line bg-surface p-4">
      <input type="hidden" name="type" value={type} />
      <input type="hidden" name="format" value="csv" />
      <div>
        <h2 className="text-sm font-semibold text-ink">{title}</h2>
        <p className="text-xs text-ink-muted">{what}</p>
      </div>
      <label className="flex flex-col gap-1 text-xs text-ink-muted">
        Province
        <select name="province" className={field} defaultValue="">
          <option value="">All provinces</option>
          {provinces.map(([c, n]) => (
            <option key={c} value={c}>{n}</option>
          ))}
        </select>
      </label>
      <div className="grid grid-cols-2 gap-2">
        <label className="flex flex-col gap-1 text-xs text-ink-muted">
          From
          <select name="from" value={from} onChange={(e) => setFrom(e.target.value)} className={field}>
            {months.filter((m) => m <= to).map((m) => <option key={m} value={m}>{monthLabel(m, "short")}</option>)}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs text-ink-muted">
          To
          <select name="to" value={to} onChange={(e) => setTo(e.target.value)} className={field}>
            {/* predictions run one month past the observed data */}
            {[...months, ...(type === "predictions" ? [shiftMonth(months[months.length - 1], 1)] : [])]
              .filter((m) => m >= from)
              .map((m) => <option key={m} value={m}>{monthLabel(m, "short")}</option>)}
          </select>
        </label>
      </div>
      <button type="submit" className="mt-auto inline-flex h-9 items-center justify-center gap-2 rounded-md bg-forest px-3 text-sm font-medium text-on-forest hover:bg-forest-2">
        <Download aria-hidden className="size-4" />
        Download CSV
      </button>
    </form>
  );
}

export function ReportsView() {
  const [month] = useUrlState("month");
  const names = useProvinceNames();
  const q = useDashboard(null, month);
  const header = <PageHeader title="Reports" purpose="Download the data as CSV, or print this month's summary with its sources." />;
  if (q.isPending) return <>{header}<LoadingBlock label="Loading report options…" className="h-48" /></>;
  if (q.isError) return <>{header}<ErrorState error={q.error} onRetry={() => q.refetch()} /></>;
  const d = q.data.data;
  if (!d.month) return <>{header}<EmptyState title="No observations yet">An administrator can import a dataset.</EmptyState></>;
  const months = [...d.available_months].reverse();
  const provinces = Object.entries(names).sort((a, b) => a[1].localeCompare(b[1]));
  const printedAt = new Date().toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Manila" });

  return (
    <>
      <div className="print:hidden">
        {header}
        <div className="grid gap-4 md:grid-cols-3">
          {TYPES.map((t) => (
            <ExportForm key={t.type} {...t} months={months} provinces={provinces} />
          ))}
        </div>
        <p className="mt-3 text-xs text-ink-muted">Each CSV starts with comment lines naming its sources and whether the data is synthetic.</p>
      </div>

      <Panel
        title={`Monthly summary, ${monthLabel(d.month)}`}
        className="mt-8 print:mt-0 print:border-0"
        action={
          <button type="button" onClick={() => window.print()} className="print:hidden inline-flex h-8 items-center gap-2 rounded-md border border-line px-3 text-sm hover:bg-muted">
            <Printer aria-hidden className="size-4" />
            Print summary
          </button>
        }
      >
        <div className="tig-print-only mb-4 border-b border-line pb-3">
          <p className="text-lg font-semibold tracking-[0.06em] text-forest">TIGAMAN</p>
          <p className="text-xs text-ink-muted">Eastern Visayas Drought Intelligence System. Printed {printedAt} (Asia/Manila).</p>
        </div>
        <p className="text-sm text-ink">{regionalCountsText(d.regional_summary)}.</p>
        {d.enso && (
          <p className="mt-1 text-sm text-ink-muted">
            ENSO: {ensoLabel(d.enso.enso_phase)}, ONI <span className="num">{signed(d.enso.oni)}</span>.
          </p>
        )}
        <div className="mt-4">
          <ProvinceTable rows={d.climate} names={names} selected={null} caption={`Drought status by province, ${monthLabel(d.month)}`} />
        </div>
        <div className="mt-4 flex flex-col gap-1 border-t border-line pt-3 text-xs text-ink-muted">
          <p>Sources: {q.data.meta.data_sources.join(", ")}. Boundaries: geoBoundaries / NAMRIA, PSA, OCHA Philippines (CC BY 3.0 IGO).</p>
          {q.data.meta.is_synthetic && (
            <p className="font-medium text-ink">
              Demonstration data: these figures are synthetic and are not observations.
            </p>
          )}
          <p>Academic research prototype. Not an official forecast; for advisories follow PAGASA.</p>
          <div className="print:hidden"><DemoBadge meta={q.data.meta} /></div>
        </div>
      </Panel>
    </>
  );
}
