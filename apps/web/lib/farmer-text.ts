/**
 * Plain-language drought words for farmers in English, Tagalog, Cebuano and Waray.
 * The Tagalog, Cebuano and Waray texts are machine-drafted and NOT yet reviewed by native speakers;
 * the UI says so until `reviewed` is set to true after a review.
 */
export const LANGS = [
  { code: "en", name: "English", reviewed: true },
  { code: "tl", name: "Tagalog", reviewed: false },
  { code: "ceb", name: "Bisaya", reviewed: false },
  { code: "war", name: "Waray", reviewed: false },
] as const;

export type Lang = (typeof LANGS)[number]["code"];

type Text = {
  title: string;
  now: string;
  next: string;
  /** drought class 0..3, then no data */
  levels: [string, string, string, string, string];
  adviceDry: string;
  adviceNormal: string;
  experimental: string;
  draft: string;
  language: string;
};

export const FARMER_TEXT: Record<Lang, Text> = {
  en: {
    title: "This month for farmers",
    now: "Now",
    next: "Next month",
    levels: ["Normal rain", "Dry", "Very dry", "Extremely dry", "No data"],
    adviceDry: "Save water, and ask your municipal agriculture office before planting.",
    adviceNormal: "Rain is normal for this time of year. Keep following PAGASA advisories.",
    experimental: "Next month is an experimental estimate, not an official forecast.",
    draft: "",
    language: "Language",
  },
  tl: {
    title: "Ngayong buwan para sa mga magsasaka",
    now: "Ngayon",
    next: "Susunod na buwan",
    levels: ["Normal ang ulan", "Tuyo", "Napakatuyo", "Lubhang tuyo", "Walang datos"],
    adviceDry: "Magtipid ng tubig, at magtanong sa municipal agriculture office bago magtanim.",
    adviceNormal: "Normal ang ulan para sa panahong ito. Patuloy na sundin ang mga abiso ng PAGASA.",
    experimental: "Ang susunod na buwan ay pagtataya lamang ng pananaliksik, hindi opisyal na forecast.",
    draft: "Draft na salin, hindi pa nasusuri.",
    language: "Wika",
  },
  ceb: {
    title: "Karong bulana para sa mga mag-uuma",
    now: "Karon",
    next: "Sunod nga bulan",
    levels: ["Normal ang ulan", "Uga", "Uga kaayo", "Grabe ka uga", "Walay datos"],
    adviceDry: "Tipigi ang tubig, ug pangutana sa municipal agriculture office sa dili pa motanom.",
    adviceNormal: "Normal ang ulan karong panahona. Padayon sa pagsunod sa mga pahibalo sa PAGASA.",
    experimental: "Ang sunod nga bulan banabana lang sa panukiduki, dili opisyal nga forecast.",
    draft: "Draft nga hubad, wala pa masusi.",
    language: "Pinulongan",
  },
  war: {
    title: "Yana nga bulan para ha mga parag-uma",
    now: "Yana",
    next: "Sunod nga bulan",
    levels: ["Normal an uran", "Mamara", "Mamara gud", "Grabe ka mamara", "Waray datos"],
    adviceDry: "Tipigi an tubig, ngan pakiana ha municipal agriculture office antes magtanom.",
    adviceNormal: "Normal an uran yana nga panahon. Padayon pagsunod ha mga pahibaro han PAGASA.",
    experimental: "An sunod nga bulan banabana la han panukiduki, diri opisyal nga forecast.",
    draft: "Draft nga hubad, waray pa masusi.",
    language: "Yinaknan",
  },
};

export function levelText(lang: Lang, classId: number | null | undefined): string {
  const l = FARMER_TEXT[lang].levels;
  return classId != null && classId >= 0 && classId <= 3 ? l[classId] : l[4];
}
