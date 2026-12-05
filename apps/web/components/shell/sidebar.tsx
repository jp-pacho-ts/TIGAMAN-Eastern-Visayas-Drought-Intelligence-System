"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { LogoMark } from "@/components/brand/logo";
import { useLang } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { ABOUT_FROM, PUBLIC_NAV, isActive, type NavItem } from "./nav";

/** Keep province/month when moving between public pages. */
export function useNavHref() {
  const params = useSearchParams();
  const keep = new URLSearchParams();
  for (const k of ["province", "month"]) {
    const v = params.get(k);
    if (v) keep.set(k, v);
  }
  const qs = keep.toString();
  return (href: string) => (qs ? `${href}?${qs}` : href);
}

export function SideLink({ item, href, active }: { item: NavItem; href: string; active: boolean }) {
  const Icon = item.icon;
  const { t } = useLang();
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cn(
        "flex h-9 items-center gap-3 rounded-md px-3 text-sm font-medium text-forest-ink transition-colors hover:bg-sidebar-accent hover:text-white focus-visible:outline-white",
        active && "bg-sidebar-accent text-white",
      )}
    >
      <Icon aria-hidden className={cn("size-4 shrink-0", active ? "text-white" : "text-forest-ink")} strokeWidth={1.75} />
      {t.nav[item.href] ?? item.label}
    </Link>
  );
}

export function Sidebar() {
  const pathname = usePathname();
  const hrefFor = useNavHref();
  const { t } = useLang();
  return (
    <aside className="print:hidden fixed inset-y-0 left-0 z-30 hidden w-60 flex-col bg-sidebar text-sidebar-foreground lg:flex">
      <Link href={hrefFor("/dashboard")} className="flex h-16 items-center gap-2.5 px-5 focus-visible:outline-white">
        <LogoMark className="size-6 text-white" />
        <span className="flex flex-col leading-tight">
          <span className="text-[15px] font-semibold tracking-[0.06em]">TIGAMAN</span>
          <span className="text-[11px] text-forest-ink">{t.tagline}</span>
        </span>
      </Link>
      <nav aria-label="Main" className="flex flex-1 flex-col gap-0.5 px-3 pt-2">
        {PUBLIC_NAV.slice(0, ABOUT_FROM).map((item) => (
          <SideLink key={item.href} item={item} href={hrefFor(item.href)} active={isActive(pathname, item.href)} />
        ))}
        <p className="mt-6 mb-1 px-3 text-[11px] font-medium tracking-[0.08em] text-forest-ink uppercase">{t.aboutSystem}</p>
        {PUBLIC_NAV.slice(ABOUT_FROM).map((item) => (
          <SideLink key={item.href} item={item} href={hrefFor(item.href)} active={isActive(pathname, item.href)} />
        ))}
      </nav>
      <p className="border-t border-sidebar-border px-5 py-4 text-xs leading-relaxed text-pretty text-forest-ink">
        {t.sidebarNote}
      </p>
    </aside>
  );
}
