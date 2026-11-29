import withSerwistInit from "@serwist/next";
import type { NextConfig } from "next";

const API_BASE_URL = process.env.API_BASE_URL ?? "http://localhost:8000";

const withSerwist = withSerwistInit({
  swSrc: "app/sw.ts",
  swDest: "public/sw.js",
  // Off in `next dev`; production builds ship the worker.
  disable: process.env.NODE_ENV === "development",
  // Client-side navigation caching is off: it would store /admin pages. Page caching lives in app/sw.ts.
  cacheOnNavigation: false,
  reloadOnOnline: false,
  additionalPrecacheEntries: [{ url: "/offline", revision: process.env.npm_package_version ?? "1" }],
});

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${API_BASE_URL}/api/v1/:path*` }];
  },
};

export default withSerwist(nextConfig);
