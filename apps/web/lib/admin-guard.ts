export const SESSION_COOKIE = "tigaman_session";

/**
 * Where a signed-out visitor of /admin/** should go. UX only: the API is the real guard
 * (it checks the cookie's signature and the admin role on every request).
 */
export function adminRedirect(pathname: string, search: string, hasSession: boolean): string | null {
  if (hasSession || !(pathname === "/admin" || pathname.startsWith("/admin/"))) return null;
  return `/login?next=${encodeURIComponent(pathname + search)}`;
}
