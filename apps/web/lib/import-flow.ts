import type { components } from "@tigaman/contracts/api";

export type Validation = components["schemas"]["ValidationResult"];

export type ImportState = {
  step: "idle" | "validating" | "preview" | "importing" | "result";
  validation: Validation | null;
  allowPartial: boolean;
  /** Rejected rows exist, so importing needs allow_partial. */
  needsPartial: boolean;
  canImport: boolean;
  imported: number | null;
  error: string | null;
};

export type ImportAction =
  | { type: "validate" }
  | { type: "validated"; result: Validation }
  | { type: "allowPartial"; value: boolean }
  | { type: "confirm" }
  | { type: "imported"; imported: number }
  | { type: "failed"; message: string }
  | { type: "reset" };

export const initialImport: ImportState = {
  step: "idle",
  validation: null,
  allowPartial: false,
  needsPartial: false,
  canImport: false,
  imported: null,
  error: null,
};

const can = (v: Validation, allowPartial: boolean) => v.accepted > 0 && (v.rejected === 0 || allowPartial);

/** validate -> preview -> (allow_partial when rows were rejected) -> confirm -> result. */
export function importReducer(s: ImportState, a: ImportAction): ImportState {
  switch (a.type) {
    case "validate":
      return { ...initialImport, step: "validating" };
    case "validated":
      return {
        ...initialImport,
        step: "preview",
        validation: a.result,
        needsPartial: a.result.rejected > 0,
        canImport: can(a.result, false),
      };
    case "allowPartial":
      return s.validation ? { ...s, allowPartial: a.value, canImport: can(s.validation, a.value) } : s;
    case "confirm":
      return s.step === "preview" && s.canImport ? { ...s, step: "importing", error: null } : s;
    case "imported":
      return { ...s, step: "result", imported: a.imported };
    case "failed":
      return { ...s, step: s.step === "importing" ? "preview" : "idle", error: a.message };
    case "reset":
      return initialImport;
  }
}
