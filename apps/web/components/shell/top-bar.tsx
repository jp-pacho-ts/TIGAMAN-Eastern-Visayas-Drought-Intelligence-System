"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, LayoutGrid, LogIn, RotateCw } from "lucide-react";
import Link from "next/link";
import { LogoMark } from "@/components/brand/logo";
import { DemoBadge } from "@/components/demo-badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useUrlState } from "@/hooks/use-url-state";
import { useDashboard } from "@/hooks/use-dashboard";
import { useSession } from "@/hooks/use-session";
import { apiGet } from "@/lib/api";
import { monthLabel } from "@/lib/format";
import { ConnectionStatus } from "./connection-status";
import { DataFreshness } from "./data-freshness";
import { NotificationBell } from "./notification-bell";

/** Newest first, from the months the API actually has. null means "latest available". */
export function monthOptions(available: string[]): { value: string | null; label: string }[] {
  return [{ value: null, label: "Latest month" }, ...available.map((v) => ({ value: v as string | null, label: monthLabel(v, "short") }))];
}

const trigger = "h-9 min-w-0 rounded-md border-line bg-surface px-3 text-sm text-ink shadow-none hover:border-line-strong/60";

export function TopBar() {
  const [province, setProvince] = useUrlState("province");
  const [month, setMonth] = useUrlState("month");
  const provinces = useQuery({ queryKey: ["provinces"], queryFn: () => apiGet("/api/v1/provinces") });

  const provinceItems = [
    { value: null as string | null, label: "All provinces" },
    ...(provinces.data?.data ?? []).map((p) => ({ value: p.code as string | null, label: p.name })),
  ];
  const latest = useDashboard(null, null);
  const months = monthOptions(latest.data?.data.available_months ?? []);

  return (
    <header className="print:hidden sticky top-0 z-20 border-b border-line bg-surface/95 backdrop-blur-[2px]">
      <div className="flex min-h-14 flex-wrap items-center gap-x-3 gap-y-2 px-4 py-2.5 lg:px-6">
        <Link href="/dashboard" className="mr-1 flex items-center gap-2 lg:hidden" aria-label="TIGAMAN home">
          <LogoMark className="size-5 text-forest" />
          <span className="text-sm font-semibold tracking-[0.06em] text-forest">TIGAMAN</span>
        </Link>

        <div className="order-last flex w-full gap-2 sm:order-none sm:w-auto">
          {provinces.isError ? (
            <button
              type="button"
              onClick={() => provinces.refetch()}
              className="inline-flex h-9 items-center gap-2 rounded-md border border-line bg-surface px-3 text-sm text-ink hover:bg-muted"
            >
              <AlertTriangle aria-hidden className="size-4 text-destructive" />
              Provinces unavailable
              <RotateCw aria-hidden className="size-3.5 text-ink-muted" />
              <span className="sr-only">Retry</span>
            </button>
          ) : (
            <Select
              items={provinceItems}
              value={province}
              onValueChange={(v) => setProvince(v as string | null)}
              disabled={provinces.isPending}
            >
              <SelectTrigger aria-label="Province" className={`${trigger} flex-1 sm:w-48 sm:flex-none`}>
                <SelectValue placeholder={provinces.isPending ? "Loading provinces…" : "All provinces"} />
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
            <SelectTrigger aria-label="Month" className={`${trigger} num w-36`}>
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
          <NotificationBell />
          <AccountButton />
        </div>
      </div>
    </header>
  );
}

/** Sign in for visitors; admins get a link to the separate admin console instead. */
function AccountButton() {
  const { isAdmin, isLoading } = useSession();
  if (isLoading) return <span aria-hidden className="h-9 w-20" />;
  const [href, label, Icon] = isAdmin ? ["/admin", "Admin console", LayoutGrid] as const : ["/login", "Sign in", LogIn] as const;
  return (
    <Link
      href={href}
      className="inline-flex h-9 items-center gap-2 rounded-md bg-forest px-3 text-sm font-medium text-white hover:bg-forest/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-2"
    >
      <Icon aria-hidden className="size-4" strokeWidth={1.75} />
      <span className="hidden sm:inline">{label}</span>
      <span className="sr-only sm:hidden">{label}</span>
    </Link>
  );
}
