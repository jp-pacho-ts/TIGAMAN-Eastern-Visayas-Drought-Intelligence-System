import { describe, expect, it } from "vitest";
import { importReducer, initialImport, type Validation } from "@/lib/import-flow";

const clean: Validation = { ingestion_run_id: 7, total: 3, accepted: 3, rejected: 0, errors: [], preview: [] };
const partial: Validation = { ...clean, accepted: 2, rejected: 1, errors: [{ row: 3, column: "spi3", message: "Not a number" }] };

describe("importReducer", () => {
  it("walks validate -> preview -> confirm -> result", () => {
    let s = importReducer(initialImport, { type: "validate" });
    expect(s.step).toBe("validating");
    s = importReducer(s, { type: "validated", result: clean });
    expect(s).toMatchObject({ step: "preview", canImport: true, needsPartial: false });
    s = importReducer(s, { type: "confirm" });
    expect(s.step).toBe("importing");
    s = importReducer(s, { type: "imported", imported: 3 });
    expect(s).toMatchObject({ step: "result", imported: 3 });
  });

  it("blocks import with rejected rows until allow_partial is set", () => {
    let s = importReducer(importReducer(initialImport, { type: "validate" }), { type: "validated", result: partial });
    expect(s).toMatchObject({ needsPartial: true, canImport: false, allowPartial: false });
    expect(importReducer(s, { type: "confirm" }).step).toBe("preview");
    s = importReducer(s, { type: "allowPartial", value: true });
    expect(s.canImport).toBe(true);
    expect(importReducer(s, { type: "confirm" }).step).toBe("importing");
  });

  it("blocks import when nothing was accepted", () => {
    const s = importReducer(initialImport, { type: "validated", result: { ...partial, accepted: 0, rejected: 3 } });
    expect(importReducer(s, { type: "allowPartial", value: true }).canImport).toBe(false);
  });

  it("returns errors to the right step and resets", () => {
    const v = importReducer(initialImport, { type: "validate" });
    expect(importReducer(v, { type: "failed", message: "bad" })).toMatchObject({ step: "idle", error: "bad" });
    const p = importReducer(importReducer(v, { type: "validated", result: clean }), { type: "confirm" });
    expect(importReducer(p, { type: "failed", message: "conflict" })).toMatchObject({ step: "preview", error: "conflict" });
    expect(importReducer(p, { type: "reset" })).toEqual(initialImport);
  });
});
