import { describe, expect, it } from "vitest";
import { routeKind } from "@/lib/pwa/cache-rules";

const at = (pathname: string, o: { method?: string; destination?: string; sameOrigin?: boolean } = {}) =>
  routeKind({ pathname, method: o.method ?? "GET", destination: o.destination ?? "", sameOrigin: o.sameOrigin ?? true });

describe("service worker route config", () => {
  it.each(["/api/v1/admin/datasets", "/api/v1/admin/activity?page=2", "/api/v1/auth/login", "/api/v1/auth/me"])(
    "never caches %s",
    (p) => expect(at(p)).toBe("network-only"),
  );

  it.each(["/admin", "/admin/models", "/admin/datasets/import"])("never caches the %s page", (p) => {
    expect(at(p, { destination: "document" })).toBe("network-only");
    expect(at(p)).toBe("network-only"); // RSC payload fetches for client navigation
  });

  it("does not mistake /administrator-like paths outside /admin", () => {
    expect(at("/adminx", { destination: "document" })).toBe("page");
  });

  it("predictions are network-first", () => {
    expect(at("/api/v1/predictions")).toBe("network-first");
    expect(at("/api/v1/predictions/latest")).toBe("network-first");
  });

  it.each([
    "/api/v1/provinces",
    "/api/v1/climate",
    "/api/v1/enso",
    "/api/v1/dashboard",
    "/api/v1/models/status",
    "/api/v1/reports/monthly",
  ])("public historical %s is stale-while-revalidate", (p) => expect(at(p)).toBe("stale-while-revalidate"));

  it("only GET is ever cached", () => {
    expect(at("/api/v1/dashboard", { method: "POST" })).toBeNull();
    expect(at("/api/v1/predictions", { method: "POST" })).toBeNull();
  });

  it("other API paths are network-only", () => {
    expect(at("/api/v1/health")).toBe("network-only");
    expect(at("/api/v1/climatex")).toBe("network-only");
  });

  it("static assets are cache-first", () => {
    expect(at("/_next/static/chunks/app.js")).toBe("cache-first");
    expect(at("/icons/icon-192.png", { destination: "image" })).toBe("cache-first");
  });

  it("public page navigations go to the page cache", () => {
    expect(at("/dashboard", { destination: "document" })).toBe("page");
  });

  it("ignores cross-origin requests", () => {
    expect(at("/tiles/1/2/3.png", { sameOrigin: false, destination: "image" })).toBeNull();
  });
});
