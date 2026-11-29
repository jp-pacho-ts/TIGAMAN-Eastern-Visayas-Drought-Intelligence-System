import { act, renderHook } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const replace = vi.fn();
let search = "";
vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace }),
  usePathname: () => "/dashboard",
  useSearchParams: () => new URLSearchParams(search),
}));

import { useUrlState } from "@/hooks/use-url-state";

describe("useUrlState", () => {
  beforeEach(() => {
    replace.mockClear();
    search = "province=PH-LEY&month=2025-11";
  });

  it("reads the param", () => {
    expect(renderHook(() => useUrlState("province")).result.current[0]).toBe("PH-LEY");
    expect(renderHook(() => useUrlState("missing")).result.current[0]).toBeNull();
  });

  it("sets the param and keeps the others", () => {
    const { result } = renderHook(() => useUrlState("province"));
    act(() => result.current[1]("PH-SAM"));
    expect(replace).toHaveBeenCalledWith("/dashboard?province=PH-SAM&month=2025-11", { scroll: false });
  });

  it("removes the param on null", () => {
    search = "province=PH-LEY";
    const { result } = renderHook(() => useUrlState("province"));
    act(() => result.current[1](null));
    expect(replace).toHaveBeenCalledWith("/dashboard", { scroll: false });
  });
});
