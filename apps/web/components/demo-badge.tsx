import { FlaskConical } from "lucide-react";
import { Badge } from "@/components/ui/badge";

/** Shown whenever an API response carries meta.is_synthetic. */
export function DemoBadge({ meta }: { meta?: { is_synthetic: boolean } | null }) {
  if (!meta?.is_synthetic) return null;
  return (
    <Badge
      variant="outline"
      className="h-6 gap-1.5 rounded-md border-dashed border-forest-2 bg-surface px-2 text-xs font-medium text-forest"
      title="These figures are synthetic demonstration data, not observations."
    >
      <FlaskConical aria-hidden className="size-3.5" />
      Demonstration data
    </Badge>
  );
}
