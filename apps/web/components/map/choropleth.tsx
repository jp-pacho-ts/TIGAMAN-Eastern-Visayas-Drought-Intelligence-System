"use client";

import { useQuery } from "@tanstack/react-query";
import type { FeatureCollection } from "geojson";
import dynamic from "next/dynamic";
import { SeverityLabel } from "@/components/severity-swatch";
import { type ClimateRow, signed } from "@/lib/format";
import { MISSING, SEVERITY_CLASSES } from "@/lib/severity";
import { useLang } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { BOUNDARY_CREDIT } from "./credit";

const ProvinceMap = dynamic(() => import("./province-map"), {
  ssr: false,
  loading: () => <MapPlaceholder text="Loading map…" />,
});

function MapPlaceholder({ text }: { text: string }) {
  return <div className="grid size-full place-items-center bg-[#E9EEF0] text-sm text-ink-muted">{text}</div>;
}

export function useBoundaries() {
  return useQuery({
    queryKey: ["boundaries"],
    queryFn: async (): Promise<FeatureCollection> => {
      const r = await fetch("/boundaries/eastern-visayas.geojson");
      if (!r.ok) throw new Error("Province boundaries could not be loaded.");
      return r.json();
    },
    staleTime: Infinity,
  });
}

/** Province code -> display name, from the boundary file. */
export function useProvinceNames(): Record<string, string> {
  const b = useBoundaries();
  return Object.fromEntries((b.data?.features ?? []).map((f) => [f.properties?.code, f.properties?.name]));
}

export function Choropleth({
  rows,
  selected,
  onSelect,
  monthText,
  className,
  dimmed,
  legend = true,
  classOverride,
  bare,
}: {
  /** province code -> class, used instead of the rows' observed class (e.g. the outlook layer) */
  classOverride?: Record<string, number | null>;
  /** full-bleed: no frame, no caption legend (the page draws its own) */
  bare?: boolean;
  dimmed?: string[];
  legend?: boolean;
  rows: ClimateRow[];
  selected: string | null;
  onSelect: (code: string) => void;
  monthText: string;
  className?: string;
}) {
  const b = useBoundaries();
  const classes = classOverride ?? Object.fromEntries(rows.map((r) => [r.province, r.drought_class]));
  // Observed SPI-3 and rain only describe the observed layer, not an outlook override.
  const details = classOverride ? undefined : Object.fromEntries(rows.map((r) => [r.province, r]));
  return (
    <figure className={cn("isolate flex flex-col overflow-hidden bg-surface", !bare && "rounded-md border border-line", className)}>
      <div className="relative min-h-0 flex-1">
        {b.isError ? (
          <MapPlaceholder text="The map could not load. The table lists every province." />
        ) : b.data ? (
          <ProvinceMap boundaries={b.data} classes={classes} selected={selected} onSelect={onSelect} monthText={monthText} dimmed={dimmed} details={details} />
        ) : (
          <MapPlaceholder text="Loading map…" />
        )}
      </div>
      <figcaption className={legend && !bare ? "border-t border-line px-3 py-2.5" : "sr-only"}>
        {legend && !bare && <MapLegend />}
        <p className="sr-only">{BOUNDARY_CREDIT}</p>
      </figcaption>
    </figure>
  );
}

export function MapLegend() {
  return (
    <ul aria-label="SPI-3 drought class" className="flex flex-wrap gap-x-4 gap-y-1.5">
      {[...SEVERITY_CLASSES, MISSING].map((s) => (
        <li key={s.key}>
          <SeverityLabel classId={s.id} className="text-xs" />
        </li>
      ))}
    </ul>
  );
}

/** Accessible table alternative to the map; the selected province's row is highlighted. */
export function ProvinceTable({
  rows,
  names,
  selected,
  onSelect,
  caption,
}: {
  rows: ClimateRow[];
  names: Record<string, string>;
  selected: string | null;
  onSelect?: (code: string) => void;
  caption: string;
}) {
  const { t } = useLang();
  const sorted = [...rows].sort((a, b) => (names[a.province] ?? a.province).localeCompare(names[b.province] ?? b.province));
  return (
    <table className="w-full text-sm">
      <caption className="sr-only">{caption}</caption>
      <thead>
        <tr className="border-b border-line text-left text-xs text-ink-muted">
          <th scope="col" className="py-2 pr-2 font-medium">{t.province}</th>
          <th scope="col" className="py-2 pr-2 font-medium">{t.status}</th>
          <th scope="col" className="py-2 pr-2 text-right font-medium">SPI-3</th>
          <th scope="col" className="py-2 text-right font-medium">{t.rainMm}</th>
        </tr>
      </thead>
      <tbody>
        {sorted.map((r) => {
          const isSel = r.province === selected;
          return (
            <tr
              key={r.province}
              aria-selected={isSel}
              className={cn("border-b border-line last:border-0", isSel && "bg-forest/[0.07]")}
            >
              <th scope="row" className="py-2 pr-2 text-left font-normal">
                {onSelect ? <button
                  type="button"
                  onClick={() => onSelect(r.province)}
                  aria-pressed={isSel}
                  className={cn("text-left hover:underline", isSel ? "font-semibold text-forest" : "text-ink")}
                >
                  {names[r.province] ?? r.province}
                </button> : names[r.province] ?? r.province}
              </th>
              <td className="py-2 pr-2">
                <SeverityLabel classId={r.drought_class} />
              </td>
              <td className="num py-2 pr-2 text-right">{r.spi3 == null ? "–" : signed(r.spi3)}</td>
              <td className="num py-2 text-right">{r.rainfall_mm == null ? "–" : Math.round(r.rainfall_mm)}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
