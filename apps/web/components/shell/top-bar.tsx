"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, RotateCw } from "lucide-react";
import Link from "next/link";
import { LogoMark } from "@/components/brand/logo";
import { DemoBadge } from "@/components/demo-badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useUrlState } from "@/hooks/use-url-state";
import { apiGet } from "@/lib/api";
import { DataFreshness } from "./data-freshness";

const MONTHS_BACK = 60;

/** Newest first, ending at the current month. null means "latest available". */
export function monthOptions(now = new Date()): { value: string | null; label: string }[] {
  const out: { value: string | null; label: string }[] = [{ value: null, label: "Latest month" }];
  for (let i = 0; i < MONTHS_BACK; i++) {
    const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - i, 1));
    const value = d.toISOString().slice(0, 7);
    out.push({ value, label: d.toLocaleDateString("en-PH", { month: "short", year: "numeric", timeZone: "UTC" }) });
  }
  return out;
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
  const months = monthOptions();

  return (
    <header className="sticky top-0 z-20 border-b border-line bg-surface/95 backdrop-blur-[2px]">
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
          <DataFreshness generatedAt={provinces.data?.meta.generated_at} />
          <DemoBadge meta={provinces.data?.meta} />
        </div>
      </div>
    </header>
  );
}
