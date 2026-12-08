"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Languages, LayoutGrid, LogIn, Moon, RotateCw, Sun } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChevronDown } from "lucide-react";
import { Popover } from "@base-ui/react/popover";
import { LogoMark } from "@/components/brand/logo";
import { DemoBadge } from "@/components/demo-badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useUrlState } from "@/hooks/use-url-state";
import { useDashboard } from "@/hooks/use-dashboard";
import { useSession } from "@/hooks/use-session";
import { apiGet } from "@/lib/api";
import { monthLabel } from "@/lib/format";
import { LANGS, type Lang } from "@/lib/i18n-text";
import { useLang } from "@/lib/i18n";
import { useTheme } from "@/lib/theme";
import { ConnectionStatus } from "./connection-status";
import { DataFreshness } from "./data-freshness";
import { NotificationBell } from "./notification-bell";
import { ABOUT_FROM, PUBLIC_NAV, isActive } from "./nav";
import { useNavHref } from "./sidebar";
import { cn } from "@/lib/utils";

/** Newest first, from the months the API actually has. null means "latest available". */
export function monthOptions(available: string[], latestLabel = "Latest month", lang: Lang = "en"): { value: string | null; label: string }[] {
  return [{ value: null, label: latestLabel }, ...available.map((v) => ({ value: v as string | null, label: monthLabel(v, "short", lang) }))];
}

const trigger = "h-9 min-w-0 rounded-md border-line bg-surface px-3 text-sm text-ink shadow-none hover:border-line-strong/60";

export function TopBar() {
  const pathname = usePathname();
  const hrefFor = useNavHref();
  const [province, setProvince] = useUrlState("province");
  const [month, setMonth] = useUrlState("month");
  const provinces = useQuery({ queryKey: ["provinces"], queryFn: () => apiGet("/api/v1/provinces") });
  const { t, lang } = useLang();

  const provinceItems = [
    { value: null as string | null, label: t.allProvinces },
    ...(provinces.data?.data ?? []).map((p) => ({ value: p.code as string | null, label: p.name })),
  ];
  const latest = useDashboard(null, null);
  const months = monthOptions(latest.data?.data.available_months ?? [], t.latestMonth, lang);

  return (
    <header className="print:hidden sticky top-0 z-30">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2 focus:text-sm focus:font-medium focus:text-chrome">
        {t.skipToContent}
      </a>
      {/* Masthead: brand and site menu, like a news or weather service. */}
      <div className="bg-chrome text-white shadow-[inset_0_-1px_0_rgb(255_255_255/0.08)]">
        <div className="flex h-14 items-center gap-6 px-4 lg:px-6">
          <Link href={hrefFor("/dashboard")} className="flex shrink-0 items-center gap-2.5 focus-visible:outline-white">
            <LogoMark className="size-6 text-white" />
            <span className="flex flex-col leading-tight">
              <span className="text-[15px] font-semibold tracking-[0.06em]">TIGAMAN</span>
              <span className="hidden text-xs text-forest-ink sm:block">{t.tagline}</span>
            </span>
          </Link>
          <nav aria-label="Main" className="hidden h-full items-stretch gap-1 lg:flex">
            {PUBLIC_NAV.slice(0, ABOUT_FROM).map((item) => (
              <TopLink key={item.href} href={hrefFor(item.href)} active={isActive(pathname, item.href)}>
                {t.nav[item.href] ?? item.label}
              </TopLink>
            ))}
            <AboutMenu hrefFor={hrefFor} pathname={pathname} />
          </nav>
          <div className="ml-auto flex items-center gap-1.5 sm:gap-2">
            <ThemeToggle />
            <LanguageSelect />
            <NotificationBell />
            <AccountButton />
          </div>
        </div>
      </div>
      {/* Toolbar: what the page shows (province, month) and how fresh it is. */}
      <div className="border-b border-line bg-surface">
        <div className="flex min-h-12 flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2 lg:px-6">
        <div className="flex w-full gap-2 sm:w-auto">
          {provinces.isError ? (
            <button
              type="button"
              onClick={() => provinces.refetch()}
              className="inline-flex h-9 items-center gap-2 rounded-md border border-line bg-surface px-3 text-sm text-ink hover:bg-muted"
            >
              <AlertTriangle aria-hidden className="size-4 text-destructive" />
              {t.provincesUnavailable}
              <RotateCw aria-hidden className="size-3.5 text-ink-muted" />
              <span className="sr-only">{t.retry}</span>
            </button>
          ) : (
            <Select
              items={provinceItems}
              value={province}
              onValueChange={(v) => setProvince(v as string | null)}
              disabled={provinces.isPending}
            >
              <SelectTrigger aria-label={t.province} className={`${trigger} flex-1 sm:w-56 sm:flex-none`}>
                <SelectValue placeholder={provinces.isPending ? t.loadingProvinces : t.allProvinces} />
              </SelectTrigger>
              <SelectContent>
                {provinceItems.map((p) => (
                  <SelectItem key={p.value ?? "all"} value={p.value}>
                    {p.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}

          <Select items={months} value={month} onValueChange={(v) => setMonth(v as string | null)}>
            <SelectTrigger aria-label={t.month} className={`${trigger} num w-auto min-w-36`}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent className="max-h-80">
              {months.map((m) => (
                <SelectItem key={m.value ?? "latest"} value={m.value} className="num">
                  {m.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

          <div className="ml-auto flex items-center gap-3">
            <ConnectionStatus />
            <DataFreshness rows={latest.data?.data.climate ?? []} />
            <DemoBadge meta={latest.data?.meta} />
            {t.draft && (
              <span className="text-xs text-ink-muted">
                {t.draft} <span lang="en">(Translation not yet reviewed.)</span>
              </span>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}

/** Sign in for visitors; admins get a link to the separate admin console instead. */
function AccountButton() {
  const { isAdmin, isLoading } = useSession();
  const { t } = useLang();
  if (isLoading) return <span aria-hidden className="h-9 w-20" />;
  const [href, label, Icon] = isAdmin ? (["/admin", t.adminConsole, LayoutGrid] as const) : (["/login", t.signIn, LogIn] as const);
  return (
    <Link
      href={href}
      className="inline-flex h-9 items-center gap-2 rounded-md bg-white px-3 text-sm font-medium text-chrome hover:bg-white/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
    >
      <Icon aria-hidden className="size-4" strokeWidth={1.75} />
      <span className="hidden sm:inline">{label}</span>
      <span className="sr-only sm:hidden">{label}</span>
    </Link>
  );
}

const topLink =
  "relative inline-flex items-center px-3 text-sm font-medium text-forest-ink transition-colors hover:text-white focus-visible:outline-white";

function TopLink({ href, active, children }: { href: string; active: boolean; children: React.ReactNode }) {
  return (
    <Link href={href} aria-current={active ? "page" : undefined} className={cn(topLink, active && "text-white")}>
      {children}
      {active && <span aria-hidden className="absolute inset-x-3 bottom-0 h-[3px] rounded-t-sm bg-white" />}
    </Link>
  );
}

/** Evaluation and Methodology sit under About, like a news site's "About" menu. */
function AboutMenu({ hrefFor, pathname }: { hrefFor: (h: string) => string; pathname: string }) {
  const items = PUBLIC_NAV.slice(ABOUT_FROM);
  const active = items.some((i) => isActive(pathname, i.href));
  const { t } = useLang();
  return (
    <Popover.Root>
      <Popover.Trigger className={cn(topLink, "gap-1", active && "text-white")}>
        {t.about}
        <ChevronDown aria-hidden className="size-3.5" />
        {active && <span aria-hidden className="absolute inset-x-3 bottom-0 h-[3px] rounded-t-sm bg-white" />}
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Positioner sideOffset={4} align="start" className="z-50">
          <Popover.Popup aria-label={t.aboutSystem} className="min-w-52 rounded-md border border-line bg-surface p-1 shadow-md outline-none">
            {items.map((i) => (
              <Popover.Close
                key={i.href}
                render={<Link href={hrefFor(i.href)} aria-current={isActive(pathname, i.href) ? "page" : undefined} />}
                className="flex h-9 items-center gap-2.5 rounded-[4px] px-3 text-sm text-ink hover:bg-muted focus-visible:bg-muted focus-visible:outline-none"
              >
                <i.icon aria-hidden className="size-4 text-ink-muted" strokeWidth={1.75} />
                {t.nav[i.href] ?? i.label}
              </Popover.Close>
            ))}
          </Popover.Popup>
        </Popover.Positioner>
      </Popover.Portal>
    </Popover.Root>
  );
}

/** App language. Non-English texts are unreviewed drafts; pages say so (see TranslationNote). */
function LanguageSelect() {
  const { lang, setLang, t } = useLang();
  const items = LANGS.map((l) => ({ value: l.code as string, label: l.name }));
  return (
    <Select items={items} value={lang} onValueChange={(v) => setLang(v as Lang)}>
      <SelectTrigger
        aria-label={t.language}
        className="h-9 w-auto gap-1.5 rounded-md border-white/30 bg-transparent px-2.5 text-sm text-white shadow-none hover:border-white/60 [&_svg]:text-white"
      >
        <Languages aria-hidden className="size-4" strokeWidth={1.75} />
        <span className="hidden sm:inline">
          <SelectValue />
        </span>
      </SelectTrigger>
      <SelectContent>
        {items.map((i) => (
          <SelectItem key={i.value} value={i.value} lang={i.value}>
            {i.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function ThemeToggle() {
  const [theme, setTheme] = useTheme();
  const { t } = useLang();
  const dark = theme === "dark";
  return (
    <button
      type="button"
      aria-label={dark ? t.lightMode : t.darkMode}
      title={dark ? t.lightMode : t.darkMode}
      onClick={() => setTheme(dark ? "light" : "dark")}
      className="grid size-9 place-items-center rounded-md border border-white/30 text-white hover:border-white/60 focus-visible:outline-white"
    >
      {dark ? <Sun aria-hidden className="size-4" /> : <Moon aria-hidden className="size-4" />}
    </button>
  );
}
