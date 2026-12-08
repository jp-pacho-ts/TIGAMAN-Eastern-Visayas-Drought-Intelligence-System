"use client";

import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Pause, Play, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useState, useSyncExternalStore } from "react";
import { RainfallSparkline } from "@/components/charts/rainfall-sparkline";
import { DemoBadge } from "@/components/demo-badge";
import { FarmerSummary } from "@/components/farmer-summary";
import { ElNinoWarning, useLatestOni } from "@/components/outlook-panel";
import { Choropleth, MapLegend, useProvinceNames } from "@/components/map/choropleth";
import { SeverityLabel } from "@/components/severity-swatch";
import { DashboardSkeleton } from "@/components/skeletons";
import { ErrorState } from "@/components/states";
import { useDashboard } from "@/hooks/use-dashboard";
import { useUrlState } from "@/hooks/use-url-state";
import { apiGet } from "@/lib/api";
import { type Story, buildStories, regionHeadline } from "@/lib/bulletin";
import { ensoLabel, monthLabel, regionalCountsText, regionalOutlook, shiftMonth, signed } from "@/lib/format";
import { useLang } from "@/lib/i18n";
import type { Dict, Lang } from "@/lib/i18n-text";
import { cn } from "@/lib/utils";

type Layer = "observed" | "outlook" | "outlook2";

// Desktop shows the bulletin in a panel on the map; phones keep it below so the map stays visible.
const WIDE = "(min-width: 1024px)";
function useWide() {
  return useSyncExternalStore(
    (cb) => {
      const m = window.matchMedia(WIDE);
      m.addEventListener("change", cb);
      return () => m.removeEventListener("change", cb);
    },
    () => window.matchMedia(WIDE).matches,
    () => false,
  );
}

const float = "rounded-md border border-line bg-surface shadow-[var(--float-shadow)]";

export function DashboardView() {
  const [province, setProvince] = useUrlState("province");
  const [month, setMonth] = useUrlState("month");
  // null = not chosen yet: open on the forecast (the app's purpose), fall back to observed when none is issued.
  const [chosenLayer, setLayer] = useState<Layer | null>(null);
  const [playing, setPlaying] = useState(false);
  const wide = useWide();
  const names = useProvinceNames();
  const { t, lang } = useLang();
  const ml = (m: string, style: "long" | "short" = "long") => monthLabel(m, style, lang);
  const region = useDashboard(null, month);

  const d = region.data?.data;
  const shownMonth = d?.month ?? null;
  const oni = useLatestOni(shownMonth);
  const trend = useQuery({
    queryKey: ["climate-trend", province, shownMonth],
    enabled: !!province && !!shownMonth,
    queryFn: () => apiGet("/api/v1/climate", { province, from: shiftMonth(shownMonth!, -11), to: shownMonth!, page_size: 12 }),
  });

  const allMonths = d ? [...d.available_months].sort() : [];
  // The URL month leads: while it loads, the previous month's data is still shown.
  const atIdx = allMonths.indexOf(month ?? shownMonth ?? "");
  useEffect(() => {
    if (!playing || !d) return; // a month is loading: keep playing
    // Decide inside the timer: a restart's jump back to the start may not be in the URL yet.
    const id = setTimeout(() => {
      if (atIdx < 0 || atIdx >= allMonths.length - 1) setPlaying(false);
      else setMonth(atIdx + 1 >= allMonths.length - 1 ? null : allMonths[atIdx + 1]);
    }, 1200);
    return () => clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- allMonths is rebuilt each render; its joined key is stable
  }, [playing, atIdx, allMonths.join(), setMonth, d]);

  if (region.isPending) return <DashboardSkeleton label={t.loadingStatus} />;
  if (region.isError) return <ErrorState error={region.error} onRetry={() => region.refetch()} />;
  if (!d || !shownMonth) {
    return <ErrorState error={new Error(t.noObservations)} />;
  }

  const stories = buildStories(d.climate, d.predictions, names, shownMonth, lang);
  // Lead with the chosen province, else the worst province in drought; with none in drought the region leads.
  const top = (province && stories.find((s) => s.province === province)) || stories.find((s) => s.classId != null && s.classId >= 1);
  const rest = stories.filter((s) => s !== top);
  const outlook = regionalOutlook(d.predictions);
  const outlook2 = regionalOutlook(d.predictions_2_months ?? []);
  const layer: Layer = chosenLayer ?? (outlook ? "outlook" : "observed");
  // The map and bulletin follow whichever forecast layer is shown; KNN classes, as for next month.
  const forecast = layer === "outlook2" ? outlook2 : outlook;
  const outlookClasses = Object.fromEntries(
    (layer === "outlook2" ? (d.predictions_2_months ?? []) : d.predictions).map((p) => [p.province, p.knn.derived_class]),
  );
  const months = allMonths;
  const idx = atIdx;
  const picked = province ? stories.find((s) => s.province === province) : undefined;
  const goMonth = (i: number) => setMonth(i >= months.length - 1 ? null : months[i]);
  const source = region.data.meta.data_sources.filter((s) => s !== "mock");
  const select = (code: string) => {
    setProvince(code);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const bulletin = (
    <>
      {/* Bulletin: reads like a news front page, worst province first. */}
      <section aria-labelledby="bulletin-title" className={wide ? "mt-5 border-t border-line pt-4" : "mx-auto w-full max-w-6xl pt-10"}>
        <div className={cn("flex flex-wrap items-baseline justify-between gap-2", !wide && "border-b-2 border-forest pb-2")}>
          <h2 id="bulletin-title" className={cn("font-semibold tracking-[-0.01em] text-forest", wide ? "text-lg" : "text-2xl")}>{t.bulletin}</h2>
          <p className="text-sm text-ink-muted">
            {t.sourceLine(ml(shownMonth), source.join(", ") || t.notStated)}
          </p>
        </div>

        <FarmerSummary
          nowText={ml(shownMonth, "short")}
          nextText={outlook ? ml(outlook.forecastMonth, "short") : undefined}
          monthText={ml(shownMonth)}
          rows={[...stories]
            .sort((a, b) => a.name.localeCompare(b.name))
            .map((s) => ({ province: s.province, name: s.name, now: s.classId, next: outlookClasses[s.province] }))}
        />

        {!top && (
          <article aria-labelledby="top-story" className={cn("grid gap-6 border-b border-line py-6", !wide && "lg:grid-cols-[3fr_2fr]")}>
            <div>
              <h3 id="top-story" className={cn("text-3xl leading-tight font-semibold tracking-[-0.015em] text-balance text-ink", wide ? "lg:text-2xl" : "lg:text-4xl")}>
                {regionHeadline(stories, shownMonth, lang)}
              </h3>
              <p className="mt-3 max-w-[65ch] text-[17px] leading-relaxed text-ink">
                {t.regionLead(regionalCountsText(d.regional_summary, lang))}
              </p>
            </div>
            <div className={cn(!wide && "lg:border-l lg:border-line lg:pl-6")}>
              <RegionOutlook outlook={outlook} t={t} lang={lang} oni={oni} />
            </div>
          </article>
        )}

        {top && !(wide && picked) && (
          <article aria-labelledby="top-story" className={cn("grid gap-6 border-b border-line py-6", !wide && "lg:grid-cols-[3fr_2fr]")}>
            <div>
              <SeverityLabel classId={top.classId} />
              <h3 id="top-story" className={cn("mt-2 text-3xl leading-tight font-semibold tracking-[-0.015em] text-balance text-ink", wide ? "lg:text-2xl" : "lg:text-4xl")}>
                {top.headline}
              </h3>
              <p className="mt-3 max-w-[65ch] text-[17px] leading-relaxed text-ink">{top.lead}</p>
              {top.outlook && <p className="mt-3 max-w-[65ch] text-[15px] text-ink-muted">{top.outlook}</p>}
              <p className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm">
                <Link href={`/monitoring?province=${top.province}&month=${shownMonth}`} className="font-medium text-forest underline underline-offset-4">
                  {t.fullDetail(top.name)}
                </Link>
                <Link href={`/predictions?province=${top.province}`} className="font-medium text-forest underline underline-offset-4">
                  {t.readOutlook}
                </Link>
              </p>
            </div>
            <div className={cn(!wide && "lg:border-l lg:border-line lg:pl-6")}>
              {province ? (
                trend.isError ? (
                  <ErrorState error={trend.error} onRetry={() => trend.refetch()} />
                ) : trend.data ? (
                  <RainfallSparkline points={trend.data.data} title={t.rainTrendTitle(top.name)} />
                ) : (
                  <p className="text-sm text-ink-muted">{t.loadingTrend}</p>
                )
              ) : (
                <RegionOutlook outlook={outlook} t={t} lang={lang} oni={oni} />
              )}
            </div>
          </article>
        )}

        <ul aria-label={t.otherProvinces} className={cn("grid", !wide && "gap-x-8 sm:grid-cols-2 lg:grid-cols-3")}>
          {rest.map((s) => (
            <StoryItem key={s.province} story={s} onShow={() => select(s.province)} t={t} />
          ))}
        </ul>

        {top && province && (
          <div className="mt-6 border-t border-line pt-6">
            <RegionOutlook outlook={outlook} t={t} lang={lang} oni={oni} />
          </div>
        )}

        <p className="mt-8 border-t border-line pt-4 pb-2 text-xs text-ink-muted">
          {t.footer}{" "}
          <Link href="/methodology" className="underline underline-offset-2">
            {t.howCalculated}
          </Link>
          .
        </p>
      </section>
    </>
  );

  return (
    <div className="flex flex-col">
      <h1 className="sr-only">Dashboard: drought bulletin for Eastern Visayas</h1>

      {/* Map stage: full-bleed, controls float over it. */}
      <section aria-label="Drought map" className="tig-stage isolate relative -mx-4 -mt-6 h-[68dvh] min-h-[420px] lg:-mx-6 lg:-mb-10 lg:h-[calc(100dvh-105px)]">
        <Choropleth
          bare
          rows={d.climate}
          classOverride={layer !== "observed" ? outlookClasses : undefined}
          selected={province}
          onSelect={select}
          monthText={layer !== "observed" && forecast ? t.outlookOn(ml(forecast.forecastMonth)) : ml(shownMonth)}
          className="size-full"
        />

        <div className={cn(float, "pointer-events-auto absolute top-[3.75rem] left-3 z-[500] max-w-[min(24rem,calc(100%-1.5rem))] p-3 lg:top-4 lg:bottom-[4.5rem] lg:left-4 lg:w-[26rem] lg:max-w-[26rem] lg:overflow-y-auto lg:overscroll-contain lg:p-4")}>
          {picked ? (
            <>
              <div className="flex items-start justify-between gap-2">
                <SeverityLabel classId={layer !== "observed" ? (outlookClasses[picked.province] ?? null) : picked.classId} />
                <button type="button" aria-label={t.close} onClick={() => setProvince(null)} className="-mt-1 -mr-1 grid size-7 place-items-center rounded-[4px] text-ink-muted hover:bg-muted hover:text-ink">
                  <X aria-hidden className="size-4" />
                </button>
              </div>
              <p className="mt-1.5 text-lg leading-snug font-semibold text-balance text-ink lg:text-xl">{picked.headline}</p>
              <p className="mt-1.5 text-sm leading-relaxed text-ink">{picked.lead}</p>
              {picked.outlook && <p className="mt-1.5 text-sm text-ink-muted">{picked.outlook}</p>}
              {layer === "outlook2" && <p className="mt-1.5 text-sm text-ink-muted">{t.twoMonthsNote}</p>}
              {picked.outlook && <ElNinoWarning oni={oni} className="mt-2" />}
              <Link href={`/monitoring?province=${picked.province}&month=${shownMonth}`} className="mt-2 inline-block text-sm font-medium text-forest underline underline-offset-4">
                {t.fullDetail(picked.name)}
              </Link>
              <div className="mt-2"><DemoBadge meta={region.data.meta} /></div>
              {wide && trend.data && (
                <div className="mt-4">
                  <RainfallSparkline points={trend.data.data} title={t.rainTrendTitle(picked.name)} />
                </div>
              )}
            </>
          ) : (<>
          <p className="text-xs text-ink-muted">
            {layer === "observed" ? t.observedIn(ml(shownMonth)) : t.outlookFor(forecast ? ml(forecast.forecastMonth) : t.notIssued)}
          </p>
          <p className="mt-1 text-lg leading-snug font-semibold text-balance text-ink lg:text-xl">
            {layer === "observed" ? regionHeadline(stories, shownMonth, lang) : outlookHeadline(forecast, t, lang)}
          </p>
          {layer === "outlook2" && <p className="mt-1 text-sm text-ink-muted">{t.twoMonthsNote}</p>}
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <DemoBadge meta={region.data.meta} />
            {d.enso && (
              <span className="text-xs text-ink-muted">
                {ensoLabel(d.enso.enso_phase)}, ONI <span className="num text-ink">{signed(d.enso.oni)}</span>
              </span>
            )}
          </div>
          </>)}
          {wide && bulletin}
        </div>

        <div role="radiogroup" aria-label="Map layer" className={cn(float, "absolute top-3 right-3 z-[500] flex p-1 lg:top-4 lg:right-4")}>
          {(["outlook", ...(outlook2 ? (["outlook2"] as const) : []), "observed"] as const).map((l) => (
            <button
              key={l}
              type="button"
              role="radio"
              aria-checked={layer === l}
              onClick={() => setLayer(l)}
              disabled={l === "outlook" && !outlook}
              className={cn(
                "h-8 rounded-[4px] px-3 text-sm font-medium text-ink-muted transition-colors hover:text-ink disabled:opacity-50",
                layer === l && "bg-forest text-on-forest hover:text-on-forest",
              )}
            >
              {l === "observed"
                ? `${ml(shownMonth, "short")} · ${t.observedTag}`
                : l === "outlook2" && outlook2
                  ? `${ml(outlook2.forecastMonth, "short")} · ${t.forecastTag}`
                  : `${outlook ? ml(outlook.forecastMonth, "short") : t.nextMonth} · ${t.forecastTag}`}
            </button>
          ))}
        </div>

        <div className="absolute inset-x-3 bottom-7 z-[500] lg:bottom-4 flex flex-col gap-2 lg:inset-x-4 lg:flex-row lg:items-end lg:justify-between">
          <div className={cn(float, "px-3 py-2")}>
            <MapLegend />
          </div>
          <div className={cn(float, "flex items-center gap-2 px-2 py-1.5 lg:min-w-[26rem]")}>
            <button type="button" aria-label={playing ? t.pause : t.playMonths} aria-pressed={playing} disabled={months.length < 2} onClick={() => {
              // Replay the last 12 months; the record goes back decades.
              if (!playing && idx >= months.length - 1) setMonth(months[Math.max(0, months.length - 12)]);
              setPlaying(!playing);
            }} className="grid size-8 place-items-center rounded-[4px] bg-forest text-on-forest hover:bg-forest-2 disabled:opacity-40">
              {playing ? <Pause aria-hidden className="size-4" /> : <Play aria-hidden className="size-4" />}
            </button>
            <button type="button" aria-label={t.previousMonth} disabled={idx <= 0} onClick={() => goMonth(idx - 1)} className="grid size-8 place-items-center rounded-[4px] text-ink hover:bg-muted disabled:opacity-40">
              <ChevronLeft aria-hidden className="size-4" />
            </button>
            <input
              type="range"
              min={0}
              max={Math.max(months.length - 1, 0)}
              value={Math.max(idx, 0)}
              onChange={(e) => goMonth(Number(e.target.value))}
              aria-label={t.month}
              aria-valuetext={ml(shownMonth)}
              className="tig-timeline min-w-0 flex-1"
            />
            <button type="button" aria-label={t.nextMonth} disabled={idx >= months.length - 1} onClick={() => goMonth(idx + 1)} className="grid size-8 place-items-center rounded-[4px] text-ink hover:bg-muted disabled:opacity-40">
              <ChevronRight aria-hidden className="size-4" />
            </button>
            <span className="num w-20 shrink-0 text-right text-sm font-medium text-ink">{ml(shownMonth, "short")}</span>
          </div>
        </div>
      </section>

      {!wide && bulletin}
    </div>
  );
}

function outlookHeadline(o: ReturnType<typeof regionalOutlook>, t: Dict, lang: Lang): string {
  if (!o) return t.noOutlook;
  return t.outlookHeadline(o.counts[1] + o.counts[2] + o.counts[3], o.total, monthLabel(o.forecastMonth, "long", lang));
}

function RegionOutlook({ outlook, t, lang, oni }: { outlook: ReturnType<typeof regionalOutlook>; t: Dict; lang: Lang; oni?: number | null }) {
  return (
    <div>
      <h3 className="text-base font-semibold text-ink">{t.regionNext}</h3>
      <p className="mt-1 text-xs text-ink-muted">{t.experimentalNote}</p>
      {outlook && <ElNinoWarning oni={oni} className="mt-3" />}
      {outlook ? (
        <>
          <p className="mt-3 text-[15px] text-ink">{outlookHeadline(outlook, t, lang)}.</p>
          <ul aria-label={t.byExpectedLevel} className="mt-3 flex flex-col gap-1.5">
            {([0, 1, 2, 3] as const).map((c) => (
              <li key={c} className="flex items-center justify-between gap-3">
                <SeverityLabel classId={c} />
                <span className="num text-sm text-ink">{outlook.counts[c]}</span>
              </li>
            ))}
          </ul>
          {outlook.disagree > 0 && (
            <p className="mt-3 text-sm text-ink-muted">
              {t.disagree(outlook.disagree, outlook.total)}
            </p>
          )}
        </>
      ) : (
        <p className="mt-3 text-sm text-ink-muted">{t.noOutlookFromMonth}</p>
      )}
    </div>
  );
}

function StoryItem({ story, onShow, t }: { story: Story; onShow: () => void; t: Dict }) {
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
          {t.showOnMap(story.name)}
        </button>
      </article>
    </li>
  );
}
