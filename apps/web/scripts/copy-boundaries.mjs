// Single source: data/boundaries/*.geojson is copied (not forked) into public/ at dev/build time.
import { copyFileSync, mkdirSync } from "node:fs";
const dir = new URL("../public/boundaries/", import.meta.url);
mkdirSync(dir, { recursive: true });
for (const name of ["eastern-visayas.geojson", "eastern-visayas-municipalities.geojson"]) {
  copyFileSync(new URL(`../../../data/boundaries/${name}`, import.meta.url), new URL(name, dir));
}
