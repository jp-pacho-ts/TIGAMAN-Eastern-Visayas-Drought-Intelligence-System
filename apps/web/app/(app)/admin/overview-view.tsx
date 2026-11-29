"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { AdminError } from "@/components/admin/admin-states";
import { Fact, NO_STORE, RUN_STATUS, StatusText, fmtDateTime, td, th } from "@/components/admin/admin-kit";
import { DemoBadge } from "@/components/demo-badge";
import { PageHeader } from "@/components/page-header";
import { EmptyState, LoadingBlock, Panel } from "@/components/states";
import { apiGet } from "@/lib/api";
import { monthLabel } from "@/lib/format";

const n = (v: number | undefined) => (v == null ? "…" : v.toLocaleString("en-PH"));

function Records() {
  const dash = useQuery({ queryKey: ["admin", "dashboard"], queryFn: () => apiGet("/api/v1/dashboard", {}, NO_STORE) });
  const months = dash.data?.data.available_months ?? [];
  const first = months.at(-1);
  const last = months[0];
  const all = useQuery({
    queryKey: ["admin", "climate-total", first, last],
    enabled: !!first,
    queryFn: () => apiGet("/api/v1/climate", { from: first!, to: last!, page_size: 1 }, NO_STORE),
  });
  const real = useQuery({ queryKey: ["admin", "datasets", 1, 1], queryFn: () => apiGet("/api/v1/admin/datasets", { page: 1, page_size: 1 }, NO_STORE) });
  const provinces = useQuery({ queryKey: ["admin", "provinces"], queryFn: () => apiGet("/api/v1/provinces", undefined, NO_STORE) });
  const preds = useQuery({ queryKey: ["admin", "predictions-total"], queryFn: () => apiGet("/api/v1/admin/predictions", { page: 1, page_size: 1 }, NO_STORE) });

  const err = dash.error ?? real.error ?? all.error ?? provinces.error ?? preds.error;
  if (err) return <AdminError error={err} onRetry={() => [dash, real, all, provinces, preds].forEach((q) => q.refetch())} />;
  const empty = dash.data && months.length === 0;

  return (
    <Panel title="Data held" action={<DemoBadge meta={dash.data?.meta} />}>
      <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3">
        <Fact label="Climate records">
          <span className="num">{empty ? "0" : n(all.data?.meta.total)}</span>
        </Fact>
        <Fact label="Imported (non-synthetic)">
          <span className="num">{n(real.data?.meta.total)}</span>
        </Fact>
        <Fact label="Provinces">
          <span className="num">{n(provinces.data?.data.length)}</span>
        </Fact>
        <Fact label="Coverage" className="col-span-2">
          {!dash.data ? "…" : empty ? "No records yet" : (
            <span className="num">
              {monthLabel(first!, "short")} – {monthLabel(last!, "short")} ({months.length} months)
            </span>
          )}
        </Fact>
        <Fact label="Predictions stored">
          <span className="num">{n(preds.data?.meta.total)}</span>
        </Fact>
      </dl>
    </Panel>
  );
}

function Systems() {
  const health = useQuery({ queryKey: ["admin", "health"], queryFn: () => apiGet("/api/v1/health", undefined, NO_STORE) });
  const models = useQuery({ queryKey: ["admin", "models-status"], queryFn: () => apiGet("/api/v1/models/status", undefined, NO_STORE) });
  return (
    <Panel title="System status">
      <dl className="grid grid-cols-2 gap-x-6 gap-y-4">
        <Fact label="API">
          {health.isError ? <StatusText ok={false}>Unreachable</StatusText> : !health.data ? "…" : <StatusText ok>Running <span className="num text-ink-muted">v{health.data.data.version}</span></StatusText>}
        </Fact>
        <Fact label="Database">
          {!health.data ? (health.isError ? "Unknown" : "…") : <StatusText ok={health.data.data.database === "ok"}>{health.data.data.database === "ok" ? "Connected" : "Unavailable"}</StatusText>}
        </Fact>
        <Fact label="Prediction provider">
          {models.isError ? "Unknown" : !models.data ? "…" : models.data.data.provider === "mock" ? "Mock (demonstration outputs)" : "Trained scikit-learn models"}
        </Fact>
        <Fact label="Provider status">
          {!models.data ? (models.isError ? "Unknown" : "…") : (
            <StatusText ok={models.data.data.status === "available"}>
              {models.data.data.status === "available" ? "Available" : "Unavailable"}
              {models.data.data.reason && <span className="text-ink-muted">: {models.data.data.reason}</span>}
            </StatusText>
          )}
        </Fact>
      </dl>
      <p className="mt-4 border-t border-line pt-3 text-sm text-ink-muted">
        Model details are on <Link href="/admin/models" className="text-forest underline underline-offset-2">Models</Link>.
      </p>
    </Panel>
  );
}

function RecentRuns() {
  const runs = useQuery({ queryKey: ["admin", "runs", 1, 5], queryFn: () => apiGet("/api/v1/admin/ingestion-runs", { page: 1, page_size: 5 }, NO_STORE) });
  return (
    <Panel title="Recent activity" action={<Link href="/admin/datasets" className="text-sm text-forest underline underline-offset-2">All dataset runs</Link>}>
      <p className="mb-3 text-sm text-ink-muted">
        The API does not expose the full activity log yet, so this shows the latest dataset runs. See{" "}
        <Link href="/admin/activity" className="text-forest underline underline-offset-2">Activity</Link>.
      </p>
      {runs.isError ? (
        <AdminError error={runs.error} onRetry={() => runs.refetch()} />
      ) : !runs.data ? (
        <LoadingBlock label="Loading dataset runs…" />
      ) : runs.data.data.length === 0 ? (
        <EmptyState title="No dataset runs yet">Validate a CSV on Datasets to start one.</EmptyState>
      ) : (
        <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label="Table, scrolls sideways on small screens">
          <table className="w-full min-w-[520px] text-sm">
            <caption className="sr-only">Latest dataset runs</caption>
            <thead>
              <tr className="border-b border-line">
                <th scope="col" className={th}>When</th>
                <th scope="col" className={th}>File</th>
                <th scope="col" className={th}>Status</th>
                <th scope="col" className={`${th} text-right`}>Accepted</th>
                <th scope="col" className={`${th} text-right`}>Rejected</th>
              </tr>
            </thead>
            <tbody>
              {runs.data.data.map((r) => (
                <tr key={r.id} className="border-b border-line last:border-0">
                  <td className={`${td} num whitespace-nowrap`}>{fmtDateTime(r.created_at)}</td>
                  <td className={`${td} max-w-56 truncate`}>{r.filename}</td>
                  <td className={td}>{RUN_STATUS[r.status]}</td>
                  <td className={`${td} num text-right`}>{r.accepted}</td>
                  <td className={`${td} num text-right`}>{r.rejected}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}

export function OverviewView() {
  return (
    <>
      <PageHeader title="Administration" purpose="What the system holds, whether its parts are running, and the latest dataset work." />
      <div className="flex flex-col gap-4">
        <div className="grid gap-4 xl:grid-cols-2">
          <Records />
          <Systems />
        </div>
        <RecentRuns />
      </div>
    </>
  );
}
