"use client";

import { FlaskConical } from "lucide-react";
import { useLang } from "@/lib/i18n";
import { Badge } from "@/components/ui/badge";

/** Shown whenever an API response carries meta.is_synthetic. */
export function DemoBadge({ meta }: { meta?: { is_synthetic: boolean } | null }) {
  const { t } = useLang();
  if (!meta?.is_synthetic) return null;
  return (
    <Badge
      variant="outline"
      className="h-6 gap-1.5 rounded-md border-dashed border-forest-2 bg-surface px-2 text-xs font-medium text-forest"
      title={t.demoTitle}
    >
      <FlaskConical aria-hidden className="size-3.5" />
      {t.demoData}
    </Badge>
  );
}
