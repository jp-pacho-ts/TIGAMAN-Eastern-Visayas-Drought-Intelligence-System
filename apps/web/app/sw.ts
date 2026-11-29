/// <reference lib="webworker" />
import type { PrecacheEntry, RouteMatchCallbackOptions, SerwistGlobalConfig, SerwistPlugin } from "serwist";
import { CacheFirst, ExpirationPlugin, NetworkFirst, NetworkOnly, Serwist, StaleWhileRevalidate } from "serwist";
import { routeKind, type RouteKind } from "@/lib/pwa/cache-rules";
import { SAVED_AT_HEADER } from "@/lib/pwa/sync";

declare global {
  interface WorkerGlobalScope extends SerwistGlobalConfig {
    __SW_MANIFEST: (PrecacheEntry | string)[] | undefined;
  }
}
declare const self: ServiceWorkerGlobalScope;

const DAY = 24 * 60 * 60;

/** Stamps the copy that goes into the cache, so the page can tell a cached answer from a live one. */
const stampSavedAt: SerwistPlugin = {
  cacheWillUpdate: async ({ response }) => {
    if (!response.ok) return null;
    const headers = new Headers(response.headers);
    headers.set(SAVED_AT_HEADER, new Date().toISOString());
    return new Response(await response.blob(), { status: response.status, statusText: response.statusText, headers });
  },
};

const is =
  (kind: RouteKind) =>
  ({ url, request, sameOrigin }: RouteMatchCallbackOptions) =>
    routeKind({ pathname: url.pathname, method: request.method, destination: request.destination, sameOrigin }) === kind;

const serwist = new Serwist({
  precacheEntries: self.__SW_MANIFEST,
  // Waiting workers stay waiting until the user accepts the "Update available" prompt (SKIP_WAITING message).
  skipWaiting: false,
  clientsClaim: true,
  navigationPreload: false,
  runtimeCaching: [
    // Order matters: first match wins. Admin and auth come first and are never cached.
    { matcher: is("network-only"), handler: new NetworkOnly() },
    {
      matcher: is("network-first"),
      handler: new NetworkFirst({
        cacheName: "api-predictions",
        networkTimeoutSeconds: 4,
        plugins: [stampSavedAt, new ExpirationPlugin({ maxEntries: 60, maxAgeSeconds: 7 * DAY })],
      }),
    },
    {
      matcher: is("stale-while-revalidate"),
      handler: new StaleWhileRevalidate({
        cacheName: "api-public",
        plugins: [stampSavedAt, new ExpirationPlugin({ maxEntries: 200, maxAgeSeconds: 7 * DAY })],
      }),
    },
    {
      matcher: is("cache-first"),
      handler: new CacheFirst({
        cacheName: "static",
        plugins: [new ExpirationPlugin({ maxEntries: 300, maxAgeSeconds: 30 * DAY })],
      }),
    },
    {
      matcher: is("page"),
      handler: new NetworkFirst({
        cacheName: "pages",
        networkTimeoutSeconds: 4,
        plugins: [new ExpirationPlugin({ maxEntries: 50, maxAgeSeconds: 7 * DAY })],
      }),
    },
  ],
  fallbacks: {
    entries: [{ url: "/offline", matcher: ({ request }) => request.destination === "document" }],
  },
});

serwist.addEventListeners();
