"use client";

import { dataFreshness, type ClimateRow } from "@/lib/format";
import { useLang } from "@/lib/i18n";

/** Freshness slot: the newest month the data covers and when it was released. Never the current clock. */
export function DataFreshness({ rows }: { rows: Pick<ClimateRow, "observation_month" | "available_at">[] }) {
  const f = dataFreshness(rows, useLang().lang);
  if (!f) return null;
  return (
    <p className="hidden text-xs text-ink-muted md:block">
      <time dateTime={f.availableAt}>{f.text}</time>
    </p>
  );
}
