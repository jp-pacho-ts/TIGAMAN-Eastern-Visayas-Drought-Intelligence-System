"use client";

import { CloudOff, Wifi } from "lucide-react";
import { useLastSynced, useOnline } from "@/hooks/use-connection";
import { useLang } from "@/lib/i18n";
import { savedTimeLabel } from "@/lib/pwa/sync";

/** Top-bar connection state: icon plus text, and when public data last came from the network. */
export function ConnectionStatus() {
  const online = useOnline();
  const synced = useLastSynced();
  const { t } = useLang();
  return (
    <p role="status" className="flex items-center gap-1.5 text-xs text-ink-muted">
      {online ? <Wifi aria-hidden className="size-3.5 text-forest-2" /> : <CloudOff aria-hidden className="size-3.5 text-ink" />}
      <span className={online ? "" : "font-medium text-ink"}>{online ? t.online : t.offline}</span>
      {synced && (
        <span className="hidden sm:inline">
          · {t.lastSynced} <time dateTime={synced}>{savedTimeLabel(synced)}</time>
        </span>
      )}
    </p>
  );
}
