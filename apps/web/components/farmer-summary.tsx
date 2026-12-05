"use client";

import { useEffect, useState } from "react";
import { FARMER_TEXT, LANGS, type Lang, levelText } from "@/lib/farmer-text";
import { severityFor } from "@/lib/severity";
import { cn } from "@/lib/utils";

const KEY = "tigaman-lang";

function useLang(): [Lang, (l: Lang) => void] {
  const [lang, setLang] = useState<Lang>("en");
  useEffect(() => {
    try {
      const saved = localStorage.getItem(KEY);
      if (LANGS.some((l) => l.code === saved)) setLang(saved as Lang);
    } catch {} // storage blocked: stay on English
  }, []);
  return [
    lang,
    (l) => {
      setLang(l);
      try {
        localStorage.setItem(KEY, l);
      } catch {}
    },
  ];
}

function Level({ lang, classId }: { lang: Lang; classId: number | null | undefined }) {
  const s = severityFor(classId);
  return (
    <span className="inline-flex items-center gap-1.5 font-semibold text-ink">
      <span
        aria-hidden
        className="size-3 shrink-0 rounded-[3px]"
        style={{ background: s.key === "missing" ? "var(--severity-missing)" : s.color }}
      />
      {levelText(lang, classId)}
    </span>
  );
}

export type FarmerRow = { province: string; name: string; now: number | null | undefined; next: number | null | undefined };

/** Plain-language drought summary per province, in the farmer's language. Colour always comes with a word. */
export function FarmerSummary({ rows, monthText }: { rows: FarmerRow[]; monthText: string }) {
  const [lang, setLang] = useLang();
  const t = FARMER_TEXT[lang];
  const reviewed = LANGS.find((l) => l.code === lang)!.reviewed;
  const dry = rows.some((r) => (r.now ?? 0) >= 1 || (r.next ?? 0) >= 1);
  return (
    <section aria-labelledby="farmer-title" lang={lang} className="border-b border-line py-6">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h2 id="farmer-title" className="text-xl font-semibold text-ink">
          {t.title} <span className="text-base font-normal text-ink-muted">· {monthText}</span>
        </h2>
        <div role="radiogroup" aria-label={t.language} className="flex rounded-md border border-line p-0.5">
          {LANGS.map((l) => (
            <button
              key={l.code}
              type="button"
              role="radio"
              aria-checked={lang === l.code}
              lang={l.code}
              onClick={() => setLang(l.code)}
              className={cn(
                "h-8 rounded-[4px] px-3 text-sm font-medium text-ink-muted hover:text-ink",
                lang === l.code && "bg-forest text-white hover:text-white",
              )}
            >
              {l.name}
            </button>
          ))}
        </div>
      </div>
      {!reviewed && (
        <p className="mt-2 text-xs text-ink-muted">
          {t.draft} <span lang="en">(Translation not yet reviewed.)</span>
        </p>
      )}
      <table className="mt-4 w-full text-[15px]">
        <thead>
          <tr className="border-b border-line text-left text-sm text-ink-muted">
            <th scope="col" className="py-2 pr-3 font-medium" lang="en">Province</th>
            <th scope="col" className="py-2 pr-3 font-medium">{t.now}</th>
            <th scope="col" className="py-2 font-medium">{t.next}</th>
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
