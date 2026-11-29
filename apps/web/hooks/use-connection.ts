"use client";

import { useSyncExternalStore } from "react";
import { readCachedAt, readLastSynced } from "@/lib/pwa/sync";

const on = (events: string[]) => (cb: () => void) => {
  events.forEach((e) => window.addEventListener(e, cb));
  return () => events.forEach((e) => window.removeEventListener(e, cb));
};
const onlineSub = on(["online", "offline"]);
const syncSub = on(["tigaman:synced", "tigaman:cache-hit", "storage"]);

/** navigator.onLine; assumes online during SSR. */
export function useOnline(): boolean {
  return useSyncExternalStore(onlineSub, () => navigator.onLine, () => true);
}

export function useLastSynced(): string | null {
  return useSyncExternalStore(syncSub, readLastSynced, () => null);
}

export function useCachedAt(): string | null {
  return useSyncExternalStore(syncSub, readCachedAt, () => null);
}
