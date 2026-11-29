import classes from "@tigaman/contracts/drought-classes.json";

export type SeverityKey = "none" | "moderate" | "severe" | "extreme" | "missing";
export type Severity = { id: number | null; key: SeverityKey; label: string; color: string };

export const SEVERITY_CLASSES: Severity[] = classes.classes.map((c) => ({
  id: c.id,
  key: c.key as SeverityKey,
  label: c.label,
  color: c.color,
}));

export const MISSING: Severity = {
  id: null,
  key: "missing",
  label: classes.missing.label,
  color: classes.missing.color,
};

/** Class id from the API to label and colour. null, undefined or an unknown id is missing data, never class 0. */
export function severityFor(classId: number | null | undefined): Severity {
  return SEVERITY_CLASSES.find((c) => c.id === classId) ?? MISSING;
}

/** `--severity-<key>` custom properties, injected once on <html>. */
export const severityCssVars = Object.fromEntries(
  [...SEVERITY_CLASSES, MISSING].map((s) => [`--severity-${s.key}`, s.color]),
) as React.CSSProperties;
