"use client";

import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { RainfallSparkline } from "@/components/charts/rainfall-sparkline";
import { DemoBadge } from "@/components/demo-badge";
import { FarmerSummary } from "@/components/farmer-summary";
import { Choropleth, MapLegend, useProvinceNames } from "@/components/map/choropleth";
import { SeverityLabel } from "@/components/severity-swatch";
import { ErrorState, LoadingBlock } from "@/components/states";
import { useDashboard } from "@/hooks/use-dashboard";
import { useUrlState } from "@/hooks/use-url-state";
import { apiGet } from "@/lib/api";
import { type Story, buildStories, regionHeadline } from "@/lib/bulletin";
import { ensoLabel, monthLabel, regionalCountsText, regionalOutlook, shiftMonth, signed } from "@/lib/format";
import { cn } from "@/lib/utils";

type Layer = "observed" | "outlook";

const float = "rounded-md border border-line bg-surface shadow-[0_2px_10px_rgb(23_56_46/0.14)]";

export function DashboardView() {
  const [province, setProvince] = useUrlState("province");
  const [month, setMonth] = useUrlState("month");
  const [layer, setLayer] = useState<Layer>("observed");
  const names = useProvinceNames();
  const region = useDashboard(null, month);

  const d = region.data?.data;
  const shownMonth = d?.month ?? null;
  const trend = useQuery({
    queryKey: ["climate-trend", province, shownMonth],
    enabled: !!province && !!shownMonth,
    queryFn: () => apiGet("/api/v1/climate", { province, from: shiftMonth(shownMonth!, -11), to: shownMonth!, page_size: 12 }),
  });

  if (region.isPending) return <LoadingBlock label="Loading this month's drought status…" className="h-64" />;
  if (region.isError) return <ErrorState error={region.error} onRetry={() => region.refetch()} />;
  if (!d || !shownMonth) {
    return <ErrorState error={new Error("No observations have been loaded yet. An administrator can import a dataset.")} />;
  }

  const stories = buildStories(d.climate, d.predictions, names, shownMonth);
  // Lead with the chosen province, else the worst province in drought; with none in drought the region leads.
  const top = (province && stories.find((s) => s.province === province)) || stories.find((s) => s.classId != null && s.classId >= 1);
  const rest = stories.filter((s) => s !== top);
  const outlook = regionalOutlook(d.predictions);
  const outlookClasses = Object.fromEntries(d.predictions.map((p) => [p.province, p.knn.derived_class]));
  const months = [...d.available_months].sort();
  const idx = months.indexOf(shownMonth);
  const goMonth = (i: number) => setMonth(i >= months.length - 1 ? null : months[i]);
  const source = region.data.meta.data_sources.filter((s) => s !== "mock");
  const select = (code: string) => {
    setProvince(code);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="flex flex-col">
      <h1 className="sr-only">Dashboard: drought bulletin for Eastern Visayas</h1>

      {/* Map stage: full-bleed, controls float over it. */}
      <section aria-label="Drought map" className="tig-stage isolate relative -mx-4 -mt-6 h-[68dvh] min-h-[420px] lg:-mx-6 lg:h-[calc(100dvh-6.5rem)]">
        <Choropleth
          bare
          rows={d.climate}
          classOverride={layer === "outlook" ? outlookClasses : undefined}
          selected={province}
          onSelect={select}
          monthText={layer === "outlook" && outlook ? `outlook for ${monthLabel(outlook.forecastMonth)}` : monthLabel(shownMonth)}
          className="size-full"
        />

        <div className={cn(float, "pointer-events-auto absolute top-[3.75rem] left-3 z-[500] max-w-[min(24rem,calc(100%-1.5rem))] p-3 lg:top-4 lg:left-4 lg:max-w-[24rem] lg:p-4")}>
          <p className="text-xs text-ink-muted">
            {layer === "observed" ? `Observed, ${monthLabel(shownMonth)}` : `Experimental outlook, ${outlook ? monthLabel(outlook.forecastMonth) : "not issued"}`}
          </p>
          <p className="mt-1 text-lg leading-snug font-semibold text-balance text-ink lg:text-xl">
            {layer === "observed" ? regionHeadline(stories, shownMonth) : outlookHeadline(outlook)}
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <DemoBadge meta={region.data.meta} />
            {d.enso && (
              <span className="text-xs text-ink-muted">
                {ensoLabel(d.enso.enso_phase)}, ONI <span className="num text-ink">{signed(d.enso.oni)}</span>
              </span>
            )}
          </div>
        </div>

        <div role="radiogroup" aria-label="Map layer" className={cn(float, "absolute top-3 right-3 z-[500] flex p-1 lg:top-4 lg:right-4")}>
          {(["observed", "outlook"] as const).map((l) => (
            <button
              key={l}
              type="button"
              role="radio"
              aria-checked={layer === l}
              onClick={() => setLayer(l)}
              disabled={l === "outlook" && !outlook}
              className={cn(
                "h-8 rounded-[4px] px-3 text-sm font-medium text-ink-muted transition-colors hover:text-ink disabled:opacity-50",
                layer === l && "bg-forest text-white hover:text-white",
              )}
            >
              {l === "observed" ? "Now" : "Next month"}
            </button>
          ))}
        </div>

        <div className="absolute inset-x-3 bottom-7 z-[500] lg:bottom-4 flex flex-col gap-2 lg:inset-x-4 lg:flex-row lg:items-end lg:justify-between">
          <div className={cn(float, "px-3 py-2")}>
            <MapLegend />
          </div>
          <div className={cn(float, "flex items-center gap-2 px-2 py-1.5 lg:min-w-[26rem]")}>
            <button type="button" aria-label="Previous month" disabled={idx <= 0} onClick={() => goMonth(idx - 1)} className="grid size-8 place-items-center rounded-[4px] text-ink hover:bg-muted disabled:opacity-40">
              <ChevronLeft aria-hidden className="size-4" />
            </button>
            <input
              type="range"
              min={0}
              max={Math.max(months.length - 1, 0)}
              value={Math.max(idx, 0)}
              onChange={(e) => goMonth(Number(e.target.value))}
              aria-label="Month"
              aria-valuetext={monthLabel(shownMonth)}
              className="tig-timeline min-w-0 flex-1"
            />
            <button type="button" aria-label="Next month" disabled={idx >= months.length - 1} onClick={() => goMonth(idx + 1)} className="grid size-8 place-items-center rounded-[4px] text-ink hover:bg-muted disabled:opacity-40">
              <ChevronRight aria-hidden className="size-4" />
            </button>
            <span className="num w-20 shrink-0 text-right text-sm font-medium text-ink">{monthLabel(shownMonth, "short")}</span>
          </div>
        </div>
      </section>

      {/* Bulletin: reads like a news front page, worst province first. */}
      <section aria-labelledby="bulletin-title" className="mx-auto w-full max-w-6xl pt-10">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b-2 border-forest pb-2">
          <h2 id="bulletin-title" className="text-2xl font-semibold tracking-[-0.01em] text-forest">Drought bulletin</h2>
          <p className="text-sm text-ink-muted">
            Eastern Visayas · {monthLabel(shownMonth)} · Source: {source.join(", ") || "not stated"}
          </p>
        </div>

        <FarmerSummary
          monthText={monthLabel(shownMonth)}
          rows={[...stories]
            .sort((a, b) => a.name.localeCompare(b.name))
            .map((s) => ({ province: s.province, name: s.name, now: s.classId, next: outlookClasses[s.province] }))}
        />

        {!top && (
          <article aria-labelledby="top-story" className="grid gap-6 border-b border-line py-6 lg:grid-cols-[3fr_2fr]">
            <div>
              <h3 id="top-story" className="text-3xl leading-tight font-semibold tracking-[-0.015em] text-balance text-ink lg:text-4xl">
                {regionHeadline(stories, shownMonth)}
              </h3>
              <p className="mt-3 max-w-[65ch] text-[17px] leading-relaxed text-ink">
                {regionalCountsText(d.regional_summary)}. Each province&apos;s rain over the past three months is listed below, driest first.
              </p>
            </div>
            <div className="lg:border-l lg:border-line lg:pl-6">
              <RegionOutlook outlook={outlook} />
            </div>
          </article>
        )}

        {top && (
          <article aria-labelledby="top-story" className="grid gap-6 border-b border-line py-6 lg:grid-cols-[3fr_2fr]">
            <div>
              <SeverityLabel classId={top.classId} />
              <h3 id="top-story" className="mt-2 text-3xl leading-tight font-semibold tracking-[-0.015em] text-balance text-ink lg:text-4xl">
                {top.headline}
              </h3>
              <p className="mt-3 max-w-[65ch] text-[17px] leading-relaxed text-ink">{top.lead}</p>
              {top.outlook && <p className="mt-3 max-w-[65ch] text-[15px] text-ink-muted">{top.outlook}</p>}
              <p className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm">
                <Link href={`/monitoring?province=${top.province}&month=${shownMonth}`} className="font-medium text-forest underline underline-offset-4">
                  Full detail for {top.name}
                </Link>
                <Link href={`/predictions?province=${top.province}`} className="font-medium text-forest underline underline-offset-4">
                  Read the outlook
                </Link>
              </p>
            </div>
            <div className="lg:border-l lg:border-line lg:pl-6">
              {province ? (
                trend.isError ? (
                  <ErrorState error={trend.error} onRetry={() => trend.refetch()} />
                ) : trend.data ? (
                  <RainfallSparkline points={trend.data.data} title={`${top.name} monthly rainfall, last 12 months`} />
                ) : (
                  <p className="text-sm text-ink-muted">Loading rainfall trend…</p>
                )
              ) : (
                <RegionOutlook outlook={outlook} />
              )}
            </div>
          </article>
        )}

        <ul aria-label="Other provinces" className="grid gap-x-8 sm:grid-cols-2 lg:grid-cols-3">
          {rest.map((s) => (
            <StoryItem key={s.province} story={s} onShow={() => select(s.province)} />
          ))}
        </ul>

        {top && province && (
          <div className="mt-6 border-t border-line pt-6">
            <RegionOutlook outlook={outlook} />
          </div>
        )}

        <p className="mt-8 border-t border-line pt-4 pb-2 text-xs text-ink-muted">
          SPI-3 compares the last three months of rain with normal for the time of year. Outlooks are experimental model output, not an official
          forecast. Follow PAGASA advisories. <Link href="/methodology" className="underline underline-offset-2">How this is calculated</Link>.
        </p>
      </section>
    </div>
  );
}

function outlookHeadline(o: ReturnType<typeof regionalOutlook>): string {
  if (!o) return "No outlook issued yet";
  const bad = o.counts[1] + o.counts[2] + o.counts[3];
  return bad ? `${bad} of ${o.total} provinces may be in drought next month` : "No province expected in drought next month";
}

function RegionOutlook({ outlook }: { outlook: ReturnType<typeof regionalOutlook> }) {
  return (
    <div>
      <h3 className="text-base font-semibold text-ink">Next month across the region</h3>
      <p className="mt-1 text-xs text-ink-muted">Experimental outlook. Model agreement is not a measure of confidence.</p>
      {outlook ? (
        <>
          <p className="mt-3 text-[15px] text-ink">{outlookHeadline(outlook)}, {monthLabel(outlook.forecastMonth)}.</p>
          <ul aria-label="Provinces by expected drought level next month" className="mt-3 flex flex-col gap-1.5">
            {([0, 1, 2, 3] as const).map((c) => (
              <li key={c} className="flex items-center justify-between gap-3">
                <SeverityLabel classId={c} />
                <span className="num text-sm text-ink">{outlook.counts[c]}</span>
              </li>
            ))}
          </ul>
          {outlook.disagree > 0 && (
            <p className="mt-3 text-sm text-ink-muted">
              Models disagree in {outlook.disagree} of {outlook.total} provinces.
            </p>
          )}
        </>
      ) : (
        <p className="mt-3 text-sm text-ink-muted">No outlook has been issued from this month&apos;s data.</p>
      )}
    </div>
  );
}

function StoryItem({ story, onShow }: { story: Story; onShow: () => void }) {
  return (
    <li className="border-b border-line py-5">
      <article aria-labelledby={`story-${story.province}`}>
        <SeverityLabel classId={story.classId} className="text-xs" />
        <h3 id={`story-${story.province}`} className="mt-1.5 text-lg leading-snug font-semibold text-balance text-ink">
          {story.headline}
        </h3>
        <p className="mt-1.5 text-sm leading-relaxed text-ink">{story.lead}</p>
        {story.outlook && <p className="mt-1.5 text-sm text-ink-muted">{story.outlook}</p>}
        <button type="button" onClick={onShow} className="mt-2 text-sm font-medium text-forest underline underline-offset-4 hover:text-forest-2">
          Show {story.name} on the map
        </button>
      </article>
    </li>
  );
}
