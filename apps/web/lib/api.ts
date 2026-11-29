import type { components, paths } from "@tigaman/contracts/api";
import { SAVED_AT_HEADER, noteCacheHit, recordSynced } from "@/lib/pwa/sync";

type GetPath = { [P in keyof paths]: paths[P] extends { get: object } ? P : never }[keyof paths];
type Ok<P extends GetPath> = paths[P] extends {
  get: { responses: { 200: { content: { "application/json": infer R } } } };
}
  ? R
  : never;
type Query<P extends GetPath> = paths[P] extends { get: { parameters: { query?: infer Q } } } ? Q : never;

export type ResponseMeta = components["schemas"]["ResponseMeta"];

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

/** Typed GET against the relative /api/v1 proxy (see next.config.ts rewrites). */
export async function apiGet<P extends GetPath>(path: P, query?: Query<P>, init?: { cache?: RequestCache }): Promise<Ok<P>> {
  const qs = query
    ? "?" + new URLSearchParams(Object.entries(query).filter(([, v]) => v != null).map(([k, v]) => [k, String(v)]))
    : "";
  return request(path + qs, { headers: { Accept: "application/json" }, credentials: "same-origin", ...init }) as Promise<Ok<P>>;
}

/** POST a JSON body or FormData. Always no-store: every POST is an auth or admin call. */
export function apiPost<T>(path: string, body?: unknown): Promise<T> {
  const form = body instanceof FormData;
  return request(path, {
    method: "POST",
    credentials: "same-origin",
    cache: "no-store",
    headers: form ? { Accept: "application/json" } : { Accept: "application/json", "Content-Type": "application/json" },
    body: form ? (body as FormData) : body === undefined ? undefined : JSON.stringify(body),
  }) as Promise<T>;
}

async function request(url: string, init: RequestInit): Promise<unknown> {
  let res: Response;
  try {
    res = await fetch(url, init);
  } catch {
    throw new ApiError(0, "NETWORK", "The TIGAMAN API could not be reached.");
  }
  const body = await res.json().catch(() => null);
  if (res.ok && (init.method ?? "GET") === "GET") trackFreshness(url, res.headers.get(SAVED_AT_HEADER));
  if (!res.ok) {
    throw new ApiError(res.status, body?.error?.code ?? "HTTP_" + res.status, body?.error?.message ?? `Request failed (${res.status}).`);
  }
  return body;
}

/** A stamped response came from the service worker cache; an unstamped one came from the network. */
function trackFreshness(url: string, savedAt: string | null) {
  if (typeof window === "undefined" || !/^\/api\/v1\/(provinces|climate|enso|dashboard|models|reports|predictions)(\/|\?|$)/.test(url)) return;
  if (savedAt) return noteCacheHit(savedAt);
  recordSynced();
  noteCacheHit(null);
}
