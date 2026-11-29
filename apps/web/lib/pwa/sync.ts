const KEY = "tigaman:last-synced";
/** Response header the service worker stamps on copies it stores; present only when the page got a cached copy. */
export const SAVED_AT_HEADER = "X-Tigaman-Saved-At";

export function recordSynced(at: Date = new Date()): void {
  try {
    localStorage.setItem(KEY, at.toISOString());
    window.dispatchEvent(new Event("tigaman:synced"));
  } catch {
    // Private mode or blocked storage: the stamp is a convenience, never required.
  }
}

export function readLastSynced(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

export function savedTimeLabel(iso: string): string {
  return new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

/** The offline banner. Never shown online; never presents cached data as current. */
export function staleNotice(s: { online: boolean; cachedAt: string | null; lastSynced: string | null }) {
  if (s.online) return null;
  const savedAt = s.cachedAt ?? s.lastSynced;
  if (!savedAt) return { savedAt: null, text: "Offline — no saved data on this device yet" };
  return { savedAt, text: `Offline — showing data saved ${savedTimeLabel(savedAt)}; may be out of date` };
}

let cachedAt: string | null = null;
/** Saved-at time of the last cached API copy the page showed; cleared by the next network response. */
export function noteCacheHit(at: string | null): void {
  cachedAt = at;
  window.dispatchEvent(new Event("tigaman:cache-hit"));
}
export const readCachedAt = () => cachedAt;
