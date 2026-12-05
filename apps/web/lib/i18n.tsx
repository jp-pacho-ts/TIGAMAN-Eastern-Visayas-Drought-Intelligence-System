"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { DICT, type Dict, LANGS, type Lang } from "./i18n-text";

const KEY = "tigaman-lang";
type Ctx = { lang: Lang; setLang: (l: Lang) => void; t: Dict };
const LangContext = createContext<Ctx>({ lang: "en", setLang: () => {}, t: DICT.en });

export function LangProvider({ children }: { children: React.ReactNode }) {
  const [lang, set] = useState<Lang>("en");
  useEffect(() => {
    try {
      const saved = localStorage.getItem(KEY);
      if (LANGS.some((l) => l.code === saved)) set(saved as Lang);
    } catch {} // storage blocked: stay on English
  }, []);
  useEffect(() => {
    document.documentElement.lang = lang === "tl" ? "tl" : lang;
  }, [lang]);
  const setLang = (l: Lang) => {
    set(l);
    try {
      localStorage.setItem(KEY, l);
    } catch {}
  };
  return <LangContext.Provider value={{ lang, setLang, t: DICT[lang] }}>{children}</LangContext.Provider>;
}

export const useLang = () => useContext(LangContext);
