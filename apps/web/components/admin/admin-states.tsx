"use client";

import { useQueryClient } from "@tanstack/react-query";
import { ShieldAlert } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { ErrorState, LoadingBlock } from "@/components/states";
import { SESSION_KEY, useSession } from "@/hooks/use-session";
import { ApiError } from "@/lib/api";

export function NotAdmin() {
  return (
    <div role="alert" className="flex max-w-xl items-start gap-3 rounded-md border border-line bg-surface p-5 text-sm">
      <ShieldAlert aria-hidden className="mt-0.5 size-4 shrink-0 text-destructive" />
      <div>
        <p className="font-medium text-ink">You are signed in, but not as an administrator</p>
        <p className="mt-1 text-ink-muted">
          Administration is limited to the research team. Sign in with an administrator account, or go back to the{" "}
          <Link href="/dashboard" className="text-forest underline underline-offset-2">
            public dashboard
          </Link>
          .
        </p>
      </div>
    </div>
  );
}

/** Sends the visitor to /login and drops the cached session. */
function useToLogin() {
  const router = useRouter();
  const pathname = usePathname();
  const client = useQueryClient();
  return () => {
    client.setQueryData(SESSION_KEY, null);
    router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  };
}

/** Admin API errors: 401 goes back to login, 403 shows the not-an-administrator state. */
export function AdminError({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const toLogin = useToLogin();
  const status = error instanceof ApiError ? error.status : null;
  useEffect(() => {
    if (status === 401) toLogin();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status]);
  if (status === 401) return <LoadingBlock label="Your session ended. Opening sign-in…" />;
  if (status === 403) return <NotAdmin />;
  return <ErrorState error={error} onRetry={onRetry} />;
}

/** Client-side gate for every /admin page. The API still checks the role on each call. */
export function AdminGate({ children }: { children: React.ReactNode }) {
  const { user, isAdmin, isLoading, error } = useSession();
  const toLogin = useToLogin();
  const signedOut = !isLoading && !error && !user;
  useEffect(() => {
    if (signedOut) toLogin();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [signedOut]);
  if (isLoading || signedOut) return <LoadingBlock label="Checking your session…" />;
  if (error) return <AdminError error={error} />;
  if (!isAdmin) return <NotAdmin />;
  return <>{children}</>;
}
