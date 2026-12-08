"use client";

import { useQuery } from "@tanstack/react-query";
import { DemoBadge } from "@/components/demo-badge";
import { DroughtProbability } from "@/components/drought-probability";
import { useProvinceNames } from "@/components/map/choropleth";
import { OutlookPanel, useLatestOni } from "@/components/outlook-panel";
import { PageHeader } from "@/components/page-header";
import { SeverityLabel } from "@/components/severity-swatch";
import { PredictionsSkeleton } from "@/components/skeletons";
import { EmptyState, ErrorState, Panel } from "@/components/states";
import { useDashboard } from "@/hooks/use-dashboard";
import { useUrlState } from "@/hooks/use-url-state";
import { apiGet } from "@/lib/api";
import { monthLabel, shiftMonth, signed } from "@/lib/format";
import { useLang } from "@/lib/i18n";

const fmtDate = (iso: string) =>
  new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Manila" });

function ProviderStatus() {
  const q = useQuery({ queryKey: ["models-status"], queryFn: () => apiGet("/api/v1/models/status") });
  const { t } = useLang();
  if (q.isPending) return <p className="text-sm text-ink-muted">{t.checkingProvider}</p>;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => q.refetch()} />;
  const s = q.data.data;
  return (
    <dl className="grid gap-3 text-sm sm:grid-cols-2">
      <div>
        <dt className="text-xs text-ink-muted">{t.provider}</dt>
        <dd className="text-ink">
          {s.provider === "mock" ? t.providerMock : t.providerSklearn}
        </dd>
      </div>
      <div>
        <dt className="text-xs text-ink-muted">{t.status}</dt>
        <dd className="text-ink">
          {s.status === "available" ? t.available : t.unavailable}
          {s.reason && <span className="text-ink-muted">: {s.reason}</span>}
        </dd>
      </div>
      {s.model_versions.map((m) => (
        <div key={m.id}>
          <dt className="text-xs text-ink-muted">{m.model_name === "knn_regressor" ? "KNN regressor" : "Decision Tree classifier"}</dt>
          <dd className="text-ink">{m.status === "unavailable" ? t.notTrained : t.version(m.version)}</dd>
        </div>
      ))}
    </dl>
  );
}

export function PredictionsView() {
  const [province, setProvince] = useUrlState("province");
  const [month] = useUrlState("month");
  const names = useProvinceNames();
  const { t, lang } = useLang();
  const dash = useDashboard(province, month);
  const oni = useLatestOni(dash.data?.data.month);
  const shown = dash.data?.data.month;
  const history = useQuery({
    queryKey: ["prediction-history", province, shown],
    enabled: !!province && !!shown,
    queryFn: () => apiGet("/api/v1/predictions/history", { province, from: shiftMonth(shown!, -10), to: shiftMonth(shown!, 1), page_size: 12 }),
  });

  const header = (
    <PageHeader
      title={t.predTitle}
      purpose={t.predPurpose}
    />
  );
  if (!province) {
    return (
      <>
        {header}
        <EmptyState title={t.whichProvince}>
          {t.eachOutlookOne}
          <span className="mt-3 flex flex-wrap justify-center gap-2">
            {Object.entries(names)
              .sort(([, a], [, b]) => a.localeCompare(b))
              .map(([code, n]) => (
                <button key={code} type="button" onClick={() => setProvince(code)} className="h-9 rounded-md border border-line-strong bg-surface px-3 text-sm font-medium text-ink hover:bg-ground focus-visible:outline-2 focus-visible:outline-forest-2">
                  {n}
                </button>
              ))}
          </span>
        </EmptyState>
      </>
    );
  }
  if (dash.isPending) return <>{header}<PredictionsSkeleton label={t.loadingOutlook} /></>;
  if (dash.isError) return <>{header}<ErrorState error={dash.error} onRetry={() => dash.refetch()} /></>;
  const p = dash.data.data.prediction;
  const name = names[province] ?? province;

  return (
    <>
      {header}
      <div className="flex flex-col gap-4">
        <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
          <OutlookPanel prediction={p} oni={oni}>
            {p ? (
              <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-line pt-3 text-xs sm:grid-cols-3">
                <div>
                  <dt className="text-ink-muted">{t.province}</dt>
                  <dd className="text-sm text-ink">{name}</dd>
                </div>
                <div>
                  <dt className="text-ink-muted">{t.issued}</dt>
                  <dd className="num text-sm text-ink">{fmtDate(p.issued_at)}</dd>
                </div>
                <div>
                  <dt className="text-ink-muted">{t.dataCutoff}</dt>
                  <dd className="num text-sm text-ink">{p.data_cutoff}</dd>
                </div>
              </dl>
            ) : (
              <p className="mt-4 text-sm text-ink-muted">
                {t.noOutlookFor(name, shown ? monthLabel(shown, "long", lang) : t.thisMonth)}
              </p>
            )}
          </OutlookPanel>
          <Panel title={t.modelProvider} action={<DemoBadge meta={dash.data.meta} />}>
            <ProviderStatus />
          </Panel>
        </div>

        <DroughtProbability province={province} month={shown ?? undefined} />

        <Panel title={t.recentOutlooks(name)}>
          {history.isError ? (
            <ErrorState error={history.error} onRetry={() => history.refetch()} />
          ) : !history.data ? (
            <p className="text-sm text-ink-muted">{t.loadingRecent}</p>
          ) : history.data.data.length === 0 ? (
            <EmptyState title={t.noEarlierTitle}>{t.noEarlierBody}</EmptyState>
          ) : (
            <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label={t.tableScrolls}>
              <table className="w-full min-w-[560px] text-sm">
                <caption className="sr-only">{t.recentOutlooks(name)}</caption>
                <thead>
                  <tr className="border-b border-line text-left text-xs text-ink-muted">
                    <th scope="col" className="py-2 pr-3 font-medium">{t.forecastMonth}</th>
                    <th scope="col" className="py-2 pr-3 font-medium">Decision Tree</th>
                    <th scope="col" className="py-2 pr-3 text-right font-medium">KNN SPI-3</th>
                    <th scope="col" className="py-2 pr-3 font-medium">KNN class</th>
                    <th scope="col" className="py-2 font-medium">{t.models}</th>
                  </tr>
                </thead>
                <tbody>
                  {history.data.data.map((h) => (
                    <tr key={h.forecast_month} className="border-b border-line last:border-0">
                      <th scope="row" className="num py-2 pr-3 text-left font-normal">{monthLabel(h.forecast_month, "short", lang)}</th>
                      <td className="py-2 pr-3"><SeverityLabel classId={h.decision_tree.class} /></td>
                      <td className="num py-2 pr-3 text-right">{signed(h.knn.spi3)}</td>
                      <td className="py-2 pr-3"><SeverityLabel classId={h.knn.derived_class} /></td>
                      <td className="py-2">{h.models_agree ? t.agree : t.disagreeWord}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>

        <p className="max-w-[75ch] text-xs text-ink-muted">
          {t.predFooter}
        </p>
      </div>
    </>
  );
}
