"use client";

import { ArrowLeft, LogOut, Menu } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { LogoMark } from "@/components/brand/logo";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { useLogout, useSession } from "@/hooks/use-session";
import { ADMIN_LINKS, isAdminActive } from "./nav";
import { NotificationBell } from "./notification-bell";
import { SideLink } from "./sidebar";

function AdminLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <>
      {ADMIN_LINKS.map((item) => (
        <span key={item.href} onClick={onNavigate}>
          <SideLink item={item} href={item.href} active={isAdminActive(pathname, item.href)} />
        </span>
      ))}
    </>
  );
}

function Brand() {
  return (
    <span className="flex flex-col leading-tight">
      <span className="text-[15px] font-semibold tracking-[0.06em]">TIGAMAN</span>
      <span className="text-xs text-forest-ink">Admin console</span>
    </span>
  );
}

/** Separate shell for /admin: its own sidebar and header, no public navigation. */
export function AdminShell({ children }: { children: React.ReactNode }) {
  const { user, isAdmin } = useSession();
  const logout = useLogout();
  const [open, setOpen] = useState(false);

  return (
    <>
      <aside className="print:hidden fixed inset-y-0 left-0 z-30 hidden w-60 flex-col bg-sidebar text-sidebar-foreground lg:flex">
        <Link href="/admin" className="flex h-16 items-center gap-2.5 px-5 focus-visible:outline-white">
          <LogoMark className="size-6 text-white" />
          <Brand />
        </Link>
        <nav aria-label="Admin" className="flex flex-1 flex-col gap-0.5 px-3 pt-2">
          <AdminLinks />
        </nav>
        <Link href="/dashboard" className="flex items-center gap-2 border-t border-sidebar-border px-5 py-4 text-sm text-forest-ink hover:text-white focus-visible:outline-white">
          <ArrowLeft aria-hidden className="size-4" strokeWidth={1.75} />
          Back to public site
        </Link>
      </aside>

      <div className="flex min-h-dvh flex-col lg:pl-60">
        <header className="print:hidden sticky top-0 z-20 border-b border-line bg-surface/95 backdrop-blur-[2px]">
          <div className="flex min-h-14 items-center gap-3 px-4 py-2.5 lg:px-6">
            <Sheet open={open} onOpenChange={setOpen}>
              <SheetTrigger aria-label="Admin menu" className="inline-flex size-9 items-center justify-center rounded-md border border-line text-ink hover:bg-muted lg:hidden">
                <Menu aria-hidden className="size-4" />
              </SheetTrigger>
              <SheetContent side="left" className="w-64 bg-sidebar text-sidebar-foreground">
                <SheetHeader>
                  <SheetTitle className="text-white">Admin console</SheetTitle>
                </SheetHeader>
                <nav aria-label="Admin" className="flex flex-col gap-0.5 px-3">
                  <AdminLinks onNavigate={() => setOpen(false)} />
                  <Link href="/dashboard" onClick={() => setOpen(false)} className="mt-4 flex h-9 items-center gap-3 px-3 text-sm text-forest-ink hover:text-white">
                    <ArrowLeft aria-hidden className="size-4" strokeWidth={1.75} />
                    Back to public site
                  </Link>
                </nav>
              </SheetContent>
            </Sheet>
            <span className="text-sm font-semibold text-ink lg:hidden">Admin console</span>

            <div className="ml-auto flex items-center gap-3">
              {isAdmin && <NotificationBell scope="admin" />}
              {user && <span className="hidden text-sm text-ink-muted md:inline">{user.email}</span>}
              {isAdmin && (
                <button
                  type="button"
                  onClick={() => logout.mutate()}
                  disabled={logout.isPending}
                  className="inline-flex h-9 items-center gap-2 rounded-md border border-line px-3 text-sm font-medium text-ink hover:bg-muted focus-visible:outline-2 focus-visible:outline-forest-2"
                >
                  <LogOut aria-hidden className="size-4" strokeWidth={1.75} />
                  {logout.isPending ? "Logging out…" : "Log out"}
                </button>
              )}
            </div>
          </div>
        </header>
        <main className="flex-1 px-4 pt-6 pb-10 lg:px-6">{children}</main>
      </div>
    </>
  );
}
