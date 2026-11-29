"use client";

import { CloudOff } from "lucide-react";
import { useCachedAt, useLastSynced, useOnline } from "@/hooks/use-connection";
import { staleNotice } from "@/lib/pwa/sync";

/** Shown only while offline, so cached figures are never read as current. Predictions keep their own issued_at. */
export function OfflineBanner() {
  const notice = staleNotice({ online: useOnline(), cachedAt: useCachedAt(), lastSynced: useLastSynced() });
  if (!notice) return null;
  return (
    <div role="status" className="print:hidden border-b border-line-strong/40 bg-muted px-4 py-2 lg:px-6">
      <p className="flex items-start gap-2 text-sm text-ink">
        <CloudOff aria-hidden className="mt-0.5 size-4 shrink-0" />
        <span>{notice.text}</span>
      </p>
    </div>
  );
}
