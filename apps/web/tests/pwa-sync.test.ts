import { afterEach, describe, expect, it, vi } from "vitest";
import { readLastSynced, recordSynced, staleNotice } from "@/lib/pwa/sync";

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

describe("last-synced store", () => {
  it("round-trips an ISO time", () => {
    recordSynced(new Date("2026-11-29T03:00:00Z"));
    expect(readLastSynced()).toBe("2026-11-29T03:00:00.000Z");
  });

  it("returns null when nothing was recorded", () => expect(readLastSynced()).toBeNull());

  it("survives localStorage throwing", () => {
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("QuotaExceeded");
    });
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("SecurityError");
    });
    expect(() => recordSynced(new Date())).not.toThrow();
    expect(readLastSynced()).toBeNull();
  });
});

describe("stale banner", () => {
  const saved = "2026-11-28T10:00:00.000Z";

  it("is hidden while online, even with cached data", () => {
    expect(staleNotice({ online: true, cachedAt: saved, lastSynced: saved })).toBeNull();
  });

  it("names the saved time when offline and serving cache", () => {
    const n = staleNotice({ online: false, cachedAt: saved, lastSynced: null });
    expect(n?.savedAt).toBe(saved);
    expect(n?.text).toMatch(/^Offline — showing data saved .+; may be out of date$/);
  });

  it("falls back to the last sync time when the cache time is unknown", () => {
    expect(staleNotice({ online: false, cachedAt: null, lastSynced: saved })?.savedAt).toBe(saved);
  });

  it("says nothing is saved when there is no time at all", () => {
    expect(staleNotice({ online: false, cachedAt: null, lastSynced: null })?.text).toBe("Offline — no saved data on this device yet");
  });
});
