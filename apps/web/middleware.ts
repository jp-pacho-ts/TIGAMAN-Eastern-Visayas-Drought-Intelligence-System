import { NextResponse, type NextRequest } from "next/server";
import { SESSION_COOKIE, adminRedirect } from "@/lib/admin-guard";

export function middleware(req: NextRequest) {
  const to = adminRedirect(req.nextUrl.pathname, req.nextUrl.search, req.cookies.has(SESSION_COOKIE));
  return to ? NextResponse.redirect(new URL(to, req.url)) : NextResponse.next();
}

export const config = { matcher: ["/admin", "/admin/:path*"] };
