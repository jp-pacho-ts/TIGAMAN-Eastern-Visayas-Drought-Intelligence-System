/** Freshness slot: when the shown data was generated. Pages pass their own response meta. */
export function DataFreshness({ generatedAt }: { generatedAt?: string | null }) {
  if (!generatedAt) return null;
  const d = new Date(generatedAt);
  if (Number.isNaN(d.getTime())) return null;
  return (
    <p className="hidden text-xs text-ink-muted md:block">
      Updated{" "}
      <time dateTime={generatedAt} className="num text-ink">
        {d.toLocaleString("en-PH", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Manila" })}
      </time>
    </p>
  );
}
