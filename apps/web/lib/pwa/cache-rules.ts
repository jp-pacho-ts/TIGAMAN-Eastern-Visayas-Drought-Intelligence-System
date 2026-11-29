/**
 * Which caching strategy the service worker uses for a request. Pure so it can be unit tested;
 * app/sw.ts maps each kind to a Serwist strategy. null means the SW does not handle it (browser default).
 */
export type RouteKind = "network-only" | "network-first" | "stale-while-revalidate" | "cache-first" | "page";

const PUBLIC_API = /^\/api\/v1\/(provinces|climate|enso|dashboard|models|reports)(\/|$)/;
const STATIC = /^\/(_next\/static\/|icons\/|boundaries\/|.*\.(?:png|svg|ico|webp|jpg|woff2?|geojson)$)/;

export function routeKind(r: { pathname: string; method: string; destination: string; sameOrigin: boolean }): RouteKind | null {
  if (r.method !== "GET" || !r.sameOrigin) return null;
  const p = r.pathname;
  // Admin and auth are checked first and never touch a cache, page or API.
  if (/^\/admin(\/|$)/.test(p) || /^\/api\/v1\/(admin|auth)(\/|$)/.test(p)) return "network-only";
  if (/^\/api\/v1\/predictions(\/|$)/.test(p)) return "network-first";
  if (PUBLIC_API.test(p)) return "stale-while-revalidate";
  if (p.startsWith("/api/")) return "network-only";
  if (STATIC.test(p)) return "cache-first";
  return "page";
}
