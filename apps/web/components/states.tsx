import { AlertTriangle, RotateCw } from "lucide-react";
import { ApiError } from "@/lib/api";
import { cn } from "@/lib/utils";

export function LoadingBlock({ label, className }: { label: string; className?: string }) {
  return (
    // Pulse only the fill, so the label keeps full AA contrast.
    <div role="status" className={cn("relative overflow-hidden rounded-md border border-line bg-surface p-5 text-sm text-ink-muted", className)}>
      <span aria-hidden className="absolute inset-0 animate-pulse bg-muted/60 motion-reduce:animate-none" />
      <span className="relative">{label}</span>
    </div>
  );
}

export function ErrorState({ error, onRetry, className }: { error: unknown; onRetry?: () => void; className?: string }) {
  const msg =
    error instanceof ApiError && error.status === 0
      ? "The TIGAMAN API could not be reached. Check that it is running on port 8000, then retry."
      : error instanceof Error
        ? error.message
        : "Something went wrong loading this data.";
  return (
    <div role="alert" className={cn("flex flex-wrap items-center gap-3 rounded-md border border-line bg-surface p-5 text-sm text-ink", className)}>
      <AlertTriangle aria-hidden className="size-4 text-destructive" />
      <span className="flex-1">{msg}</span>
      {onRetry && (
        <button type="button" onClick={onRetry} className="inline-flex items-center gap-1.5 rounded-md border border-line px-3 py-1.5 hover:bg-muted">
          <RotateCw aria-hidden className="size-3.5" />
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title, children, className }: { title: string; children?: React.ReactNode; className?: string }) {
  return (
    <div className={cn("rounded-md border border-dashed border-line-strong/50 bg-surface p-5 text-sm", className)}>
      <p className="font-medium text-ink">{title}</p>
      {children && <div className="mt-1 text-ink-muted">{children}</div>}
    </div>
  );
}

export function Panel({ title, action, children, className }: { title?: string; action?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <section className={cn("rounded-md border border-line bg-surface", className)}>
      {title && (
        <header className="flex items-center justify-between gap-3 border-b border-line px-4 py-3">
          <h2 className="text-sm font-semibold text-ink">{title}</h2>
          {action}
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  );
}
