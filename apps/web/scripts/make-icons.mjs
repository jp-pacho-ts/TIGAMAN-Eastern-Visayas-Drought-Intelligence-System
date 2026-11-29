// Generates the PWA PNG icons from the SVG mark in app/icon.svg. Run: node scripts/make-icons.mjs
// Outputs (committed): public/icons/icon-{192,512}.png, public/icons/icon-maskable-512.png, app/apple-icon.png.
import { mkdirSync, readFileSync } from "node:fs";
import sharp from "sharp";

const root = new URL("../", import.meta.url);
const rounded = readFileSync(new URL("app/icon.svg", root));
// Full-bleed square with the same mark at 60% so it stays inside the maskable safe zone (and iOS rounds its own corners).
const mark = rounded.toString().match(/<g[\s\S]*<\/g>/)[0];
const fullBleed = Buffer.from(
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="#17382E"/><g transform="translate(3.2 3.2) scale(0.8)">${mark}</g></svg>`,
);

mkdirSync(new URL("public/icons/", root), { recursive: true });
const out = (svg, size, path) => sharp(svg, { density: 1200 }).resize(size, size).png().toFile(new URL(path, root).pathname.replace(/^\/(\w:)/, "$1"));
await Promise.all([
  out(rounded, 192, "public/icons/icon-192.png"),
  out(rounded, 512, "public/icons/icon-512.png"),
  out(fullBleed, 512, "public/icons/icon-maskable-512.png"),
  out(fullBleed, 180, "app/apple-icon.png"),
]);
