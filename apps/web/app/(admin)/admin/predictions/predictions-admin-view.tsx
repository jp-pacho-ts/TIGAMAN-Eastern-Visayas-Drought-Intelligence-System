"use client";

import { useProvinceNames } from "@/components/map/choropleth";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { components } from "@tigaman/contracts/api";
import { AlertTriangle } from "lucide-react";
import { useState } from "react";
import { ADMIN_PAGE_SIZE, NO_STORE, Pager, fmtDateTime, td, th } from "@/components/admin/admin-kit";
import { AdminError } from "@/components/admin/admin-states";
import { DemoBadge } from "@/components/demo-badge";
import { OutlookPanel } from "@/components/outlook-panel";
import { PageHeader } from "@/components/page-header";
import { SeverityLabel } from "@/components/severity-swatch";
import { EmptyState, LoadingBlock, Panel } from "@/components/states";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ApiError, apiGet, apiPost } from "@/lib/api";
import { monthLabel, signed } from "@/lib/format";

type Generated = components["schemas"]["SuccessResponse_PredictionData_"];
const trigger = "h-9 w-full rounded-md border-line bg-surface px-3 text-sm text-ink shadow-none sm:w-52";

function Generate() {
  const client = useQueryClient();
  const provinces = useQuery({ queryKey: ["admin", "provinces"], queryFn: () => apiGet("/api/v1/provinces", undefined, NO_STORE) });
  const dash = useQuery({ queryKey: ["admin", "dashboard"], queryFn: () => apiGet("/api/v1/dashboard", {}, NO_STORE) });
  const [province, setProvince] = useState<string | null>(null);
  const [month, setMonth] = useState<string | null>(null);
  const gen = useMutation({
    mutationFn: () => apiPost<Generated>("/api/v1/admin/predictions/generate", { province, observation_month: month }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["admin", "predictions"] }),
  });

  const authErr = [provinces.error, dash.error, gen.error].find((e) => e instanceof ApiError && (e.status === 401 || e.status === 403));
  if (authErr) return <AdminError error={authErr} />;
  if (provinces.isError || dash.isError) return <AdminError error={provinces.error ?? dash.error} onRetry={() => [provinces, dash].forEach((q) => q.refetch())} />;

  const provItems = (provinces.data?.data ?? []).map((p) => ({ value: p.code, label: p.name }));
  const monthItems = (dash.data?.data.available_months ?? []).map((m) => ({ value: m, label: monthLabel(m, "short") }));
  const name = provItems.find((p) => p.value === province)?.label;

  return (
    <div className="grid gap-4 lg:grid-cols-[2fr_3fr]">
      <Panel title="Generate an outlook">
        <form
          className="flex flex-col gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (province && month) gen.mutate();
          }}
        >
          <div className="flex flex-col gap-1.5">
            <span id="gen-province" className="text-sm font-medium text-ink">Province</span>
            <Select items={provItems} value={province} onValueChange={(v) => { setProvince(v as string | null); gen.reset(); }} disabled={provinces.isPending}>
              <SelectTrigger aria-labelledby="gen-province" className={trigger}>
                <SelectValue placeholder={provinces.isPending ? "Loading provinces…" : "Choose a province"} />
              </SelectTrigger>
              <SelectContent>
                {provItems.map((p) => (
                  <SelectItem key={p.value} value={p.value}>{p.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="flex flex-col gap-1.5">
            <span id="gen-month" className="text-sm font-medium text-ink">Observation month</span>
            <Select items={monthItems} value={month} onValueChange={(v) => { setMonth(v as string | null); gen.reset(); }} disabled={dash.isPending}>
              <SelectTrigger aria-labelledby="gen-month" className={`${trigger} num`}>
                <SelectValue placeholder={dash.isPending ? "Loading months…" : "Choose a month"} />
              </SelectTrigger>
              <SelectContent className="max-h-80">
                {monthItems.map((m) => (
                  <SelectItem key={m.value} value={m.value} className="num">{m.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <p className="text-xs text-ink-muted">Months with observed data. The outlook is for the month after.</p>
          </div>
          {gen.isError && (
            <p role="alert" className="flex items-start gap-2 rounded-md border border-destructive/40 px-3 py-2.5 text-sm text-ink">
              <AlertTriangle aria-hidden className="mt-0.5 size-4 shrink-0 text-destructive" />
              {gen.error instanceof ApiError && gen.error.code === "PROVIDER_UNAVAILABLE"
                ? `The prediction provider is unavailable: ${gen.error.message}`
                : gen.error instanceof Error ? gen.error.message : "Generation failed."}
            </p>
          )}
          <div>
            <Button type="submit" disabled={!province || !month || gen.isPending} className="h-9 rounded-md bg-forest text-on-forest hover:bg-forest/90">
              {gen.isPending ? "Generating and saving…" : "Generate and save outlook"}
            </Button>
            <p className="mt-2 text-xs text-ink-muted">Saved as soon as it is generated. It appears on the public Predictions page.</p>
          </div>
        </form>
      </Panel>
      <OutlookPanel prediction={gen.data?.data}>
        {gen.data ? (
          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line pt-3 text-xs text-ink-muted">
            <span>{name}</span>
            <span>Issued <span className="num text-ink">{fmtDateTime(gen.data.data.issued_at)}</span></span>
            <span>Provider <span className="text-ink">{gen.data.data.provider === "mock" ? "mock" : "scikit-learn"}</span></span>
            <DemoBadge meta={gen.data.meta} />
          </div>
        ) : (
          <p className="mt-4 text-sm text-ink-muted">Choose a province and month, then generate. The result shows here exactly as the public sees it.</p>
        )}
      </OutlookPanel>
    </div>
  );
}

function History() {
  const names = useProvinceNames();
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["admin", "predictions", page, ADMIN_PAGE_SIZE],
    queryFn: () => apiGet("/api/v1/admin/predictions", { page, page_size: ADMIN_PAGE_SIZE }, NO_STORE),
  });
  return (
    <Panel title="Prediction history" action={<DemoBadge meta={q.data?.meta} />}>
      {q.isError ? (
        <AdminError error={q.error} onRetry={() => q.refetch()} />
      ) : !q.data ? (
        <LoadingBlock label="Loading predictions…" />
      ) : q.data.meta.total === 0 ? (
        <EmptyState title="No predictions stored yet">Generate one above.</EmptyState>
      ) : (
        <>
          <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label="Table, scrolls sideways on small screens">
            <table className="w-full min-w-[720px] text-sm">
              <caption className="sr-only">Stored predictions, newest first</caption>
              <thead>
                <tr className="border-b border-line">
                  <th scope="col" className={th}>Province</th>
                  <th scope="col" className={th}>Forecast month</th>
                  <th scope="col" className={th}>Decision Tree</th>
                  <th scope="col" className={`${th} text-right`}>KNN SPI-3</th>
                  <th scope="col" className={th}>KNN class</th>
                  <th scope="col" className={th}>Models</th>
                  <th scope="col" className={th}>Provider</th>
                  <th scope="col" className={th}>Issued</th>
                </tr>
              </thead>
              <tbody>
                {q.data.data.map((p, i) => (
                  <tr key={`${p.province}-${p.forecast_month}-${p.issued_at}-${i}`} className="border-b border-line last:border-0">
                    <td className={td}>{names[p.province] ?? p.province}</td>
                    <td className={`${td} num whitespace-nowrap`}>{monthLabel(p.forecast_month, "short")}</td>
                    <td className={td}><SeverityLabel classId={p.decision_tree.class} /></td>
                    <td className={`${td} num text-right`}>{signed(p.knn.spi3)}</td>
                    <td className={td}><SeverityLabel classId={p.knn.derived_class} /></td>
                    <td className={td}>{p.models_agree ? "Agree" : "Disagree"}</td>
                    <td className={td}>{p.provider === "mock" ? "Mock" : "scikit-learn"}{p.is_synthetic && <span className="text-ink-muted"> (demo)</span>}</td>
                    <td className={`${td} num whitespace-nowrap`}>{fmtDateTime(p.issued_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager page={page} total={q.data.meta.total} onPage={setPage} label="Prediction history" />
        </>
      )}
    </Panel>
  );
}

export function PredictionsAdminView() {
  return (
    <>
      <PageHeader title="Predictions" purpose="Generate an experimental outlook for one province from a month of observed data, and review every stored outlook." />
      <div className="flex flex-col gap-4">
        <Generate />
        <History />
      </div>
    </>
  );
}
