"use client";

import { useLang } from "@/lib/i18n";
import { severityText } from "@/lib/i18n-text";
import { cn } from "@/lib/utils";
import { severityFor } from "@/lib/severity";

/** Severity always shows as colour plus its text label. */
export function SeverityLabel({ classId, className }: { classId: number | null | undefined; className?: string }) {
  const s = severityFor(classId);
  const { lang } = useLang();
  return (
    <span className={cn("inline-flex items-center gap-2 text-sm text-ink", className)}>
      <span
        aria-hidden
        data-severity={s.key}
        className={cn("size-3 shrink-0 rounded-[2px] border border-line-strong", s.key === "missing" && "hatch-missing")}
        style={s.key === "missing" ? undefined : { backgroundColor: s.color }}
      />
      {severityText(lang, classId, s.label)}
    </span>
  );
}
