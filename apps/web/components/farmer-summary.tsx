"use client";

import { useLang } from "@/lib/i18n";
import type { Lang } from "@/lib/i18n-text";
import { DICT } from "@/lib/i18n-text";
import { severityFor } from "@/lib/severity";

function Level({ lang, classId }: { lang: Lang; classId: number | null | undefined }) {
  const s = severityFor(classId);
  return (
    <span className="inline-flex items-center gap-1.5 font-semibold text-ink">
      <span
        aria-hidden
        className="size-3 shrink-0 rounded-[3px] border border-line-strong"
        style={{ background: s.key === "missing" ? "var(--severity-missing)" : s.color }}
      />
      {DICT[lang].farmerLevels[classId != null && classId >= 0 && classId <= 3 ? classId : 4]}
    </span>
  );
}

export type FarmerRow = { province: string; name: string; now: number | null | undefined; next: number | null | undefined };

/** Plain-language drought summary per province, in the farmer's language. Colour always comes with a word. */
export function FarmerSummary({
  rows,
  monthText,
  nowText,
  nextText,
}: {
  rows: FarmerRow[];
  monthText: string;
  /** Column headings as month names; relative words go stale once the forecast month has started. */
  nowText?: string;
  nextText?: string;
}) {
  const { lang, t } = useLang();
  const dry = rows.some((r) => (r.now ?? 0) >= 1 || (r.next ?? 0) >= 1);
  return (
    <section aria-labelledby="farmer-title" className="border-b border-line py-6">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h3 id="farmer-title" className="text-lg font-semibold text-ink">
          {t.farmerTitle} <span className="text-base font-normal text-ink-muted">· {monthText}</span>
        </h3>
      </div>
      <table className="mt-4 w-full text-[15px]">
        <thead>
          <tr className="border-b border-line text-left text-sm text-ink-muted">
            <th scope="col" className="py-2 pr-3 font-medium">{t.province}</th>
            <th scope="col" className="py-2 pr-3 font-medium">{nowText ?? t.now}</th>
            <th scope="col" className="py-2 font-medium">{nextText ? `${nextText} · ${t.forecastTag}` : t.nextMonth}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.province} className="border-b border-line last:border-0">
              <th scope="row" className="py-2.5 pr-3 text-left font-normal" lang="en">{r.name}</th>
              <td className="py-2.5 pr-3"><Level lang={lang} classId={r.now} /></td>
              <td className="py-2.5"><Level lang={lang} classId={r.next} /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-4 text-[17px] font-medium text-ink">{dry ? t.adviceDry : t.adviceNormal}</p>
      <p className="mt-1 text-sm text-ink-muted">{t.experimental}</p>
    </section>
  );
}
