import { describe, expect, it } from "vitest";
import classes from "@tigaman/contracts/drought-classes.json";
import { MISSING, SEVERITY_CLASSES, severityCssVars, severityFor } from "@/lib/severity";

describe("severityFor", () => {
  it("maps every contract class id to its label and colour", () => {
    for (const c of classes.classes) {
      expect(severityFor(c.id)).toMatchObject({ id: c.id, key: c.key, label: c.label, color: c.color });
    }
    expect(SEVERITY_CLASSES).toHaveLength(classes.classes.length);
  });

  it("treats null, undefined and unknown ids as missing, never class 0", () => {
    for (const v of [null, undefined, 99]) {
      expect(severityFor(v)).toBe(MISSING);
    }
    expect(MISSING).toMatchObject({ key: "missing", label: classes.missing.label, color: classes.missing.color });
    expect(severityFor(0).key).toBe("none");
  });

  it("exposes CSS variables from the JSON", () => {
    expect(severityCssVars).toMatchObject({ "--severity-moderate": classes.classes[1].color, "--severity-missing": classes.missing.color });
  });
});
