"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LogOut, MoreHorizontal } from "lucide-react";
import { useLogout, useSession } from "@/hooks/use-session";
import { useState } from "react";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { cn } from "@/lib/utils";
import { ADMIN_LINKS, ADMIN_NAV, PUBLIC_NAV, TAB_COUNT, isActive, isAdminActive } from "./nav";
import { useNavHref } from "./sidebar";

const tab =
  "flex min-h-14 flex-1 flex-col items-center justify-center gap-1 px-0.5 text-[11px] font-medium leading-none text-ink-muted";

export function BottomNav() {
  const pathname = usePathname();
  const hrefFor = useNavHref();
  const [open, setOpen] = useState(false);
  const tabs = PUBLIC_NAV.slice(0, TAB_COUNT);
  const { isAdmin } = useSession();
  const logout = useLogout();
  const admin = isAdmin ? ADMIN_LINKS : ADMIN_NAV;
  const more = [...PUBLIC_NAV.slice(TAB_COUNT), ...admin];
  const moreActive = more.some((i) => isActive(pathname, i.href));

  return (
    <nav
      aria-label="Main"
      className="print:hidden fixed inset-x-0 bottom-0 z-30 flex border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] lg:hidden"
    >
      {tabs.map(({ href, label, icon: Icon }) => {
        const active = isActive(pathname, href);
        return (
          <Link key={href} href={hrefFor(href)} aria-current={active ? "page" : undefined} className={cn(tab, active && "text-forest")}>
            <Icon aria-hidden className="size-5" strokeWidth={active ? 2.25 : 1.75} />
            <span className="max-w-full truncate">{label}</span>
          </Link>
        );
      })}
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetTrigger className={cn(tab, moreActive && "text-forest")}>
          <MoreHorizontal aria-hidden className="size-5" strokeWidth={moreActive ? 2.25 : 1.75} />
          More
        </SheetTrigger>
        <SheetContent side="bottom" className="rounded-t-md pb-[max(1rem,env(safe-area-inset-bottom))]">
          <SheetHeader>
            <SheetTitle>More</SheetTitle>
          </SheetHeader>
          <ul className="flex flex-col px-2">
            {more.map(({ href, label, icon: Icon }) => {
              const active = isAdminActive(pathname, href);
              return (
                <li key={href}>
                  <Link
                    href={admin.some((a) => a.href === href) ? href : hrefFor(href)}
                    onClick={() => setOpen(false)}
                    aria-current={active ? "page" : undefined}
                    className={cn("flex h-12 items-center gap-3 rounded-md px-3 text-[15px] text-ink hover:bg-muted", active && "font-semibold text-forest")}
                  >
                    <Icon aria-hidden className="size-5 text-ink-muted" strokeWidth={1.75} />
                    {label}
                  </Link>
                </li>
              );
            })}
            {isAdmin && (
              <li>
                <button
                  type="button"
                  onClick={() => {
                    setOpen(false);
                    logout.mutate();
                  }}
                  className="flex h-12 w-full items-center gap-3 rounded-md px-3 text-left text-[15px] text-ink hover:bg-muted"
                >
                  <LogOut aria-hidden className="size-5 text-ink-muted" strokeWidth={1.75} />
                  Log out
                </button>
              </li>
            )}
          </ul>
        </SheetContent>
      </Sheet>
    </nav>
  );
}
