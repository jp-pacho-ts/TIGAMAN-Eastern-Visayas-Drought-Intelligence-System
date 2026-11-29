// Single source: data/boundaries/eastern-visayas.geojson is copied (not forked) into public/ at dev/build time.
import { copyFileSync, mkdirSync } from "node:fs";
const src = new URL("../../../data/boundaries/eastern-visayas.geojson", import.meta.url);
const dir = new URL("../public/boundaries/", import.meta.url);
mkdirSync(dir, { recursive: true });
copyFileSync(src, new URL("eastern-visayas.geojson", dir));
