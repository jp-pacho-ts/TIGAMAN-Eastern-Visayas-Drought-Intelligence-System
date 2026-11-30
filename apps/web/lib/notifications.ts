import { monthLabel } from "./format";

export type Notice = { id: string; kind: "drought" | "outlook" | "data" | "admin"; title: string; body: string; href?: string };

type ClimateRow = { province: string; observation_month: string; drought_class: number | null; drought_label: string };
type PredictionRow = { province: string; forecast_month: string; knn: { derived_class: number; label: string } };
type ActivityRow = { id: number; action: string; created_at: string; user_email?: string | null; metadata: Record<string, unknown> };

/** Public notices, derived from the latest dashboard data: drought now, a worse outlook, and the newest data month. */
export function publicNotices(climate: ClimateRow[], predictions: PredictionRow[], names: Record<string, string>, latestMonth?: string): Notice[] {
  const name = (code: string) => names[code] ?? code;
  const now = new Map(climate.map((c) => [c.province, c]));
  const out: Notice[] = [];
  for (const c of climate) {
    if (c.drought_class != null && c.drought_class >= 1) {
      out.push({
        id: `drought-${c.province}-${c.observation_month}`,
        kind: "drought",
        title: `${name(c.province)}: ${c.drought_label}`,
        body: `Observed SPI-3 for ${monthLabel(c.observation_month)}.`,
        href: `/monitoring?province=${c.province}&month=${c.observation_month}`,
      });
    }
  }
  for (const p of predictions) {
    const current = now.get(p.province)?.drought_class;
    if (current != null && p.knn.derived_class > current) {
      out.push({
        id: `outlook-${p.province}-${p.forecast_month}`,
        kind: "outlook",
        title: `${name(p.province)}: outlook worsens`,
        body: `Experimental outlook for ${monthLabel(p.forecast_month)}: ${p.knn.label}.`,
        href: `/predictions?province=${p.province}`,
      });
    }
  }
  if (latestMonth) {
    out.push({ id: `data-${latestMonth}`, kind: "data", title: "New data available", body: `Observations through ${monthLabel(latestMonth)}.`, href: "/dashboard" });
  }
  return out;
}

const ADMIN_TITLES: Record<string, string> = {
  datasets_import: "Dataset import",
  predictions_generate: "Prediction generated",
  login_failure: "Failed sign-in attempt",
};

/** Admin notices: imports, generated predictions and failed sign-ins from the activity log. */
export function adminNotices(activity: ActivityRow[]): Notice[] {
  return activity
    .filter((a) => a.action in ADMIN_TITLES)
    .map((a) => {
      const outcome = a.action === "datasets_import" ? String(a.metadata.outcome ?? "") : "";
      const failed = outcome && outcome !== "imported";
      return {
        id: `admin-${a.id}`,
        kind: "admin" as const,
        title: failed ? "Dataset import failed" : ADMIN_TITLES[a.action],
        body: `${new Date(a.created_at).toLocaleString("en-PH")}${a.user_email ? ` · ${a.user_email}` : ""}${failed ? ` · ${outcome}` : ""}`,
        href: "/admin/activity",
      };
    });
}

const SEEN_KEY = "tigaman.seen-notices";

export function readSeen(): Set<string> {
  try {
    return new Set(JSON.parse(localStorage.getItem(SEEN_KEY) ?? "[]") as string[]);
  } catch {
    return new Set();
  }
}

export function markSeen(ids: string[]): void {
  try {
    const all = [...new Set([...readSeen(), ...ids])].slice(-300);
    localStorage.setItem(SEEN_KEY, JSON.stringify(all));
  } catch {
    // shortcut: seen state is a per-browser convenience; without storage every notice stays unread.
  }
}
