"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import type { components } from "@tigaman/contracts/api";
import { AlertTriangle, CheckCircle2, Download, FileUp } from "lucide-react";
import { useReducer, useRef, useState } from "react";
import { ADMIN_PAGE_SIZE, Fact, NO_STORE, Pager, RUN_STATUS, fmtDateTime, rows, td, th } from "@/components/admin/admin-kit";
import { AdminError } from "@/components/admin/admin-states";
import { PageHeader } from "@/components/page-header";
import { SeverityLabel } from "@/components/severity-swatch";
import { EmptyState, LoadingBlock, Panel } from "@/components/states";
import { Button } from "@/components/ui/button";
import { ApiError, apiGet, apiPost } from "@/lib/api";
import { CSV_HEADER, checkCsvFile, templateCsvHref } from "@/lib/csv";
import { monthLabel, signed } from "@/lib/format";
import { importReducer, initialImport, type Validation } from "@/lib/import-flow";

type DatasetRow = components["schemas"]["DatasetRow"];
type Ok<T> = { data: T };

const num = (v: string | number | null) => (v == null || v === "" ? "No data" : String(v));
const spi = (v: string | number | null) => (v == null || v === "" ? "No data" : signed(Number(v)));

function apiMessage(e: unknown) {
  if (e instanceof ApiError) {
    if (e.status === 413) return "The API rejected this file as larger than its size limit.";
    return e.message;
  }
  return "Something went wrong. Try again.";
}

function RowsTable({ data, caption }: { data: DatasetRow[]; caption: string }) {
  return (
    <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label="Table, scrolls sideways on small screens">
      <table className="w-full min-w-[640px] text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-line">
            <th scope="col" className={th}>Province</th>
            <th scope="col" className={th}>Month</th>
            <th scope="col" className={`${th} text-right`}>Rainfall (mm)</th>
            <th scope="col" className={`${th} text-right`}>SPI-3</th>
            <th scope="col" className={th}>Class</th>
            <th scope="col" className={th}>Source</th>
          </tr>
        </thead>
        <tbody>
          {data.map((r, i) => (
            <tr key={`${r.province_code}-${r.observation_month}-${i}`} className="border-b border-line last:border-0">
              <td className={`${td} num`}>{r.province_code}</td>
              <td className={`${td} num whitespace-nowrap`}>{monthLabel(r.observation_month, "short")}</td>
              <td className={`${td} num text-right`}>{num(r.rainfall_mm)}</td>
              <td className={`${td} num text-right`}>{spi(r.spi3)}</td>
              <td className={td}><SeverityLabel classId={r.drought_class} /></td>
              <td className={`${td} max-w-48 truncate`}>{r.data_source}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Preview({ v }: { v: Validation }) {
  return (
    <div className="flex flex-col gap-4">
      <dl className="grid grid-cols-3 gap-4 sm:max-w-md">
        <Fact label="Rows read"><span className="num">{v.total}</span></Fact>
        <Fact label="Accepted"><span className="num">{v.accepted}</span></Fact>
        <Fact label="Rejected"><span className={v.rejected ? "num font-semibold text-destructive" : "num"}>{v.rejected}</span></Fact>
      </dl>
      {v.errors.length > 0 && (
        <div>
          <h3 className="mb-1 text-sm font-semibold text-ink">Rejected rows</h3>
          <p className="mb-2 text-sm text-ink-muted">
            {v.rejected > v.errors.length ? `Showing the first ${v.errors.length} problems. ` : ""}Row numbers count the header as row 1.
          </p>
          <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label="Table, scrolls sideways on small screens">
            <table className="w-full text-sm">
              <caption className="sr-only">Rows the API rejected and why</caption>
              <thead>
                <tr className="border-b border-line">
                  <th scope="col" className={`${th} text-right`}>Row</th>
                  <th scope="col" className={th}>Column</th>
                  <th scope="col" className={th}>Problem</th>
                </tr>
              </thead>
              <tbody>
                {v.errors.map((e, i) => (
                  <tr key={`${e.row}-${e.column}-${i}`} className="border-b border-line last:border-0">
                    <td className={`${td} num text-right`}>{e.row}</td>
                    <td className={`${td} num`}>{e.column}</td>
                    <td className={td}>{e.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      {v.preview.length > 0 && (
        <div>
          <h3 className="mb-1 text-sm font-semibold text-ink">Rows that will be imported</h3>
          <p className="mb-2 text-sm text-ink-muted">
            {v.accepted > v.preview.length ? `First ${v.preview.length} of ${v.accepted}. ` : ""}Drought classes are computed by the API from SPI-3.
          </p>
          <RowsTable data={v.preview} caption="Preview of accepted rows" />
        </div>
      )}
    </div>
  );
}

function ImportFlow() {
  const [s, dispatch] = useReducer(importReducer, initialImport);
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [authError, setAuthError] = useState<unknown>(null);
  const input = useRef<HTMLInputElement>(null);
  const client = useQueryClient();

  const fail = (e: unknown) => {
    if (e instanceof ApiError && (e.status === 401 || e.status === 403)) setAuthError(e);
    dispatch({ type: "failed", message: apiMessage(e) });
  };

  const validate = async () => {
    if (!file) return;
    const problem = checkCsvFile(file);
    setFileError(problem);
    if (problem) return;
    dispatch({ type: "validate" });
    const body = new FormData();
    body.append("file", file);
    try {
      const res = await apiPost<Ok<Validation>>("/api/v1/admin/datasets/validate", body);
      dispatch({ type: "validated", result: res.data });
      client.invalidateQueries({ queryKey: ["admin", "runs"] });
    } catch (e) {
      fail(e);
    }
  };

  const confirm = async () => {
    if (!s.validation || !s.canImport) return;
    dispatch({ type: "confirm" });
    try {
      const res = await apiPost<Ok<{ imported: number }>>("/api/v1/admin/datasets/import", {
        ingestion_run_id: s.validation.ingestion_run_id,
        allow_partial: s.allowPartial,
      });
      dispatch({ type: "imported", imported: res.data.imported });
    } catch (e) {
      fail(e);
    }
    client.invalidateQueries({ queryKey: ["admin"] });
  };

  const restart = () => {
    dispatch({ type: "reset" });
    setFile(null);
    setFileError(null);
    if (input.current) input.current.value = "";
  };

  if (authError) return <AdminError error={authError} />;

  return (
    <Panel
      title="Import a CSV"
      action={
        <a href={templateCsvHref()} download="tigaman-template.csv" className="inline-flex items-center gap-1.5 text-sm text-forest underline underline-offset-2">
          <Download aria-hidden className="size-3.5" />
          Template CSV
        </a>
      }
    >
      <ol className="mb-4 flex flex-wrap gap-x-5 gap-y-1 text-sm" aria-label="Import steps">
        {(["Choose file", "Check rows", "Import", "Done"] as const).map((label, i) => {
          const at = { idle: 0, validating: 1, preview: 1, importing: 2, result: 3 }[s.step];
          return (
            <li key={label} aria-current={i === at ? "step" : undefined} className={i === at ? "font-semibold text-ink" : i < at ? "text-ink" : "text-ink-muted"}>
              <span className="num mr-1.5">{i + 1}.</span>
              {label}
            </li>
          );
        })}
      </ol>

      {s.error && (
        <p role="alert" className="mb-4 flex items-start gap-2 rounded-md border border-destructive/40 px-3 py-2.5 text-sm text-ink">
          <AlertTriangle aria-hidden className="mt-0.5 size-4 shrink-0 text-destructive" />
          {s.error}
        </p>
      )}

      {(s.step === "idle" || s.step === "validating") && (
        <div className="flex flex-col gap-3">
          <p className="max-w-[65ch] text-sm text-ink-muted">
            One row per province and month, at most 2 MB. Required columns: <code className="num break-all text-ink">{CSV_HEADER}</code>. Leave
            rainfall or SPI-3 empty when there is no value; never write 0 for missing.
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex h-9 cursor-pointer items-center gap-2 rounded-md border border-line-strong/50 bg-surface px-3 text-sm text-ink hover:bg-muted focus-within:ring-2 focus-within:ring-forest-2/40">
              <FileUp aria-hidden className="size-4" />
              {file ? "Change file" : "Choose CSV file"}
              <input
                ref={input}
                type="file"
                accept=".csv,text/csv"
                className="sr-only"
                aria-describedby={fileError ? "file-error" : undefined}
                onChange={(e) => {
                  const f = e.target.files?.[0] ?? null;
                  setFile(f);
                  setFileError(f ? checkCsvFile(f) : null);
                }}
              />
            </label>
            {file && <span className="num max-w-64 truncate text-sm text-ink">{file.name} ({Math.ceil(file.size / 1024)} KB)</span>}
            <Button type="button" onClick={validate} disabled={!file || !!fileError || s.step === "validating"} className="h-9 rounded-md bg-forest text-on-forest hover:bg-forest/90">
              {s.step === "validating" ? "Checking rows…" : "Check rows"}
            </Button>
          </div>
          {fileError && (
            <p id="file-error" role="alert" className="text-sm text-destructive">
              {fileError}
            </p>
          )}
          <p className="text-xs text-ink-muted">Checking stores nothing in the climate tables. Rows are written only when you confirm the import.</p>
        </div>
      )}

      {(s.step === "preview" || s.step === "importing") && s.validation && (
        <div className="flex flex-col gap-4">
          <Preview v={s.validation} />
          <div className="flex flex-col gap-3 border-t border-line pt-4">
            {s.validation.accepted === 0 ? (
              <p className="text-sm text-ink">No rows passed the checks, so there is nothing to import. Fix the file and check it again.</p>
            ) : s.needsPartial ? (
              <label className="flex max-w-[65ch] items-start gap-2 text-sm text-ink">
                <input
                  type="checkbox"
                  className="mt-0.5 size-4 accent-forest"
                  checked={s.allowPartial}
                  onChange={(e) => dispatch({ type: "allowPartial", value: e.target.checked })}
                />
                <span>
                  Import the {rows(s.validation.accepted)} that passed and skip the {rows(s.validation.rejected)} that were rejected.
                </span>
              </label>
            ) : null}
            <div className="flex flex-wrap gap-2">
              {s.validation.accepted > 0 && (
                <Button type="button" onClick={confirm} disabled={!s.canImport || s.step === "importing"} className="h-9 rounded-md bg-forest text-on-forest hover:bg-forest/90">
                  {s.step === "importing" ? "Importing…" : `Import ${rows(s.validation.accepted)}`}
                </Button>
              )}
              <Button type="button" variant="outline" onClick={restart} disabled={s.step === "importing"} className="h-9 rounded-md">
                Start over
              </Button>
            </div>
          </div>
        </div>
      )}

      {s.step === "result" && s.validation && (
        <div className="flex flex-col gap-3">
          <p role="status" className="flex items-center gap-2 text-sm font-medium text-ink">
            <CheckCircle2 aria-hidden className="size-4 text-forest-2" />
            Imported {rows(s.imported ?? 0)} from {file?.name ?? "the file"}.
          </p>
          <dl className="grid grid-cols-3 gap-4 sm:max-w-md">
            <Fact label="Run"><span className="num">#{s.validation.ingestion_run_id}</span></Fact>
            <Fact label="Imported"><span className="num">{s.imported}</span></Fact>
            <Fact label="Skipped"><span className="num">{s.validation.rejected}</span></Fact>
          </dl>
          <div>
            <Button type="button" variant="outline" onClick={restart} className="h-9 rounded-md">
              Import another file
            </Button>
          </div>
        </div>
      )}
    </Panel>
  );
}

function Runs() {
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["admin", "runs", page, ADMIN_PAGE_SIZE],
    queryFn: () => apiGet("/api/v1/admin/ingestion-runs", { page, page_size: ADMIN_PAGE_SIZE }, NO_STORE),
  });
  return (
    <Panel title="Ingestion runs">
      {q.isError ? (
        <AdminError error={q.error} onRetry={() => q.refetch()} />
      ) : !q.data ? (
        <LoadingBlock label="Loading ingestion runs…" />
      ) : q.data.meta.total === 0 ? (
        <EmptyState title="No runs yet">Each checked CSV creates a run.</EmptyState>
      ) : (
        <>
          <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label="Table, scrolls sideways on small screens">
            <table className="w-full min-w-[600px] text-sm">
              <caption className="sr-only">Ingestion runs, newest first</caption>
              <thead>
                <tr className="border-b border-line">
                  <th scope="col" className={`${th} text-right`}>Run</th>
                  <th scope="col" className={th}>When</th>
                  <th scope="col" className={th}>File</th>
                  <th scope="col" className={th}>Status</th>
                  <th scope="col" className={`${th} text-right`}>Rows</th>
                  <th scope="col" className={`${th} text-right`}>Accepted</th>
                  <th scope="col" className={`${th} text-right`}>Rejected</th>
                </tr>
              </thead>
              <tbody>
                {q.data.data.map((r) => (
                  <tr key={r.id} className="border-b border-line last:border-0">
                    <td className={`${td} num text-right`}>#{r.id}</td>
                    <td className={`${td} num whitespace-nowrap`}>{fmtDateTime(r.created_at)}</td>
                    <td className={`${td} max-w-56 truncate`}>{r.filename}</td>
                    <td className={td}>{RUN_STATUS[r.status]}</td>
                    <td className={`${td} num text-right`}>{r.total}</td>
                    <td className={`${td} num text-right`}>{r.accepted}</td>
                    <td className={`${td} num text-right`}>{r.rejected}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager page={page} total={q.data.meta.total} onPage={setPage} label="Ingestion runs" />
        </>
      )}
    </Panel>
  );
}

function Records() {
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["admin", "datasets", page, ADMIN_PAGE_SIZE],
    queryFn: () => apiGet("/api/v1/admin/datasets", { page, page_size: ADMIN_PAGE_SIZE }, NO_STORE),
  });
  return (
    <Panel title="Imported records">
      <p className="mb-3 text-sm text-ink-muted">Non-synthetic climate records only, newest month first. Demonstration data is not listed here.</p>
      {q.isError ? (
        <AdminError error={q.error} onRetry={() => q.refetch()} />
      ) : !q.data ? (
        <LoadingBlock label="Loading records…" />
      ) : q.data.meta.total === 0 ? (
        <EmptyState title="No imported records yet">Records appear here after the first confirmed import.</EmptyState>
      ) : (
        <>
          <RowsTable data={q.data.data} caption="Imported climate records" />
          <Pager page={page} total={q.data.meta.total} onPage={setPage} label="Imported records" />
        </>
      )}
    </Panel>
  );
}

export function DatasetsView() {
  return (
    <>
      <PageHeader title="Datasets" purpose="Check a CSV of observed rainfall and SPI-3, review what the API accepts, then import it." />
      <div className="flex flex-col gap-4">
        <ImportFlow />
        <Runs />
        <Records />
      </div>
    </>
  );
}
