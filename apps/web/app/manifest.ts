import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "TIGAMAN — Eastern Visayas Drought Intelligence System",
    short_name: "TIGAMAN",
    description: "Province-level drought status and an experimental outlook for Eastern Visayas.",
    start_url: "/dashboard",
    scope: "/",
    display: "standalone",
    theme_color: "#17382E",
    background_color: "#F5F6F2",
    // PNGs come from app/icon.svg via scripts/make-icons.mjs.
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/icons/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
