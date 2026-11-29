import { ChevronLeft, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

export const ADMIN_PAGE_SIZE = 20;

export const rows = (n: number) => `${n} ${n === 1 ? "row" : "rows"}`;

export const RUN_STATUS = { validated: "Checked, not imported", imported: "Imported", failed: "Failed" } as const;
/** Admin data is never cached, by the browser or the service worker. */
export const NO_STORE = { cache: "no-store" } as const;

export const fmtDateTime = (iso: string) =>
  new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Manila" });

export const th = "py-2 pr-3 text-left text-xs font-medium text-ink-muted whitespace-nowrap";
export const td = "py-2 pr-3 align-top";

export function Pager({ page, total, pageSize = ADMIN_PAGE_SIZE, onPage, label }: { page: number; total: number; pageSize?: number; onPage: (p: number) => void; label: string }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const btn =
    "inline-flex h-8 items-center gap-1 rounded-md border border-line px-2.5 text-sm text-ink hover:bg-muted disabled:pointer-events-none disabled:opacity-50";
  return (
    <nav aria-label={`${label} pages`} className="mt-3 flex items-center justify-between gap-3 text-sm text-ink-muted">
      <span className="num">
        {total === 0 ? "0 rows" : `${(page - 1) * pageSize + 1}–${Math.min(page * pageSize, total)} of ${total}`}
      </span>
      <span className="flex items-center gap-2">
        <button type="button" className={btn} disabled={page <= 1} onClick={() => onPage(page - 1)}>
          <ChevronLeft aria-hidden className="size-4" />
          Previous
        </button>
        <span className="num">
          {page} / {pages}
        </span>
        <button type="button" className={btn} disabled={page >= pages} onClick={() => onPage(page + 1)}>
          Next
          <ChevronRight aria-hidden className="size-4" />
        </button>
      </span>
    </nav>
  );
}

/** Label/value pair in a dense stat row. Not a hero metric: same size as the rest of the panel. */
export function Fact({ label, children, className }: { label: string; children: React.ReactNode; className?: string }) {
  return (
    <div className={cn("min-w-0", className)}>
      <dt className="text-xs text-ink-muted">{label}</dt>
      <dd className="mt-0.5 text-sm text-ink">{children}</dd>
    </div>
  );
}

export function StatusText({ ok, children }: { ok: boolean; children: React.ReactNode }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span aria-hidden className={cn("size-2 rounded-full border", ok ? "border-forest-2 bg-forest-2" : "border-destructive bg-surface")} />
      {children}
    </span>
  );
}
