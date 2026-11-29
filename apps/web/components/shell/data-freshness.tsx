import { dataFreshness, type ClimateRow } from "@/lib/format";

/** Freshness slot: the newest month the data covers and when it was released. Never the current clock. */
export function DataFreshness({ rows }: { rows: Pick<ClimateRow, "observation_month" | "available_at">[] }) {
  const f = dataFreshness(rows);
  if (!f) return null;
  return (
    <p className="hidden text-xs text-ink-muted md:block">
      <time dateTime={f.availableAt}>{f.text}</time>
    </p>
  );
}
