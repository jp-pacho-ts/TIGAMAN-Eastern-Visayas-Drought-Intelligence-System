# TIGAMAN design system

The web app (`apps/web`) follows the owner's chosen direction: a straight forest-green GIS dashboard. The quality bar is PAGASA / Climate.gov, US Drought Monitor, Windy / Ventusky and the Linear / Vercel dashboards. No gradients, glass, glow or hero sections.

Tokens live in `apps/web/app/globals.css` as CSS variables and are mapped into Tailwind v4 through `@theme inline`. Use the Tailwind names (`bg-forest`, `text-ink-muted`, `border-line`) rather than raw hex values.

## Colour tokens

| Token | Tailwind | Hex | Use |
|---|---|---|---|
| `--forest` | `forest` | #17382E | Sidebar, primary actions, brand |
| `--forest-2` | `forest-2` | #426B57 | Secondary brand, focus ring |
| `--forest-ink` | `forest-ink` | #C9D6CE | Secondary text on forest |
| `--ground` | `ground` / `background` | #F5F6F2 | Page background |
| `--surface` | `surface` / `card` | #FFFFFF | Panels, top bar, popovers |
| `--ink` | `ink` / `foreground` | #202923 | Body text |
| `--ink-muted` | `ink-muted` | #66736B | Secondary text |
| `--line` | `line` / `border` | #DDE3DD | 1px panel borders |
| `--line-strong` | `line-strong` | #66736B | Swatch outlines |

### Text contrast (WCAG 2.2 AA)

| Text | Background | Ratio | Result |
|---|---|---|---|
| #202923 ink | #FFFFFF surface | 14.97:1 | Pass |
| #202923 ink | #F5F6F2 ground | 13.79:1 | Pass |
| #66736B muted | #FFFFFF surface | 4.97:1 | Pass |
| #66736B muted | #F5F6F2 ground | 4.57:1 | Pass (keep muted text at 14px or more) |
| #FFFFFF | #17382E forest | 12.79:1 | Pass |
| #C9D6CE forest-ink | #17382E forest | 8.52:1 | Pass |
| #FFFFFF | #426B57 forest-2 | 6.05:1 | Pass |
| #17382E forest | #F5F6F2 ground | 11.79:1 | Pass |

`--line` (#DDE3DD, 1.30:1 on white) is a decorative divider only. Nothing may rely on it alone to carry meaning.

## Severity scale

The SPI-3 drought classes and their colours come only from `packages/contracts/drought-classes.json`. The web app imports the JSON in `apps/web/lib/severity.ts` and injects `--severity-<key>` variables on `<html>`, so the hex values are written once. Use `severityFor(classId)` to get the label and colour. `null`, `undefined` or an unknown id returns the missing class, never class 0.

| id | Key | Label | Colour | Swatch on white | Label text (#202923 on white) |
|---|---|---|---|---|---|
| 0 | none | No drought | #DCEBE3 | 1.23:1 (outlined) | 14.97:1 |
| 1 | moderate | Moderate drought | #F2B544 | 1.83:1 (outlined) | 14.97:1 |
| 2 | severe | Severe drought | #D8672A | 3.56:1 | 14.97:1 |
| 3 | extreme | Extreme drought | #8E1F1F | 8.88:1 | 14.97:1 |
| null | missing | No data | #A3A8A4 + hatch | 2.42:1 (outlined) | 14.97:1 |

How the scale stays accessible:

- **Severity always pairs colour with its text label.** Never show a swatch, map fill or chip on colour alone. `SeverityLabel` (`components/severity-swatch.tsx`) renders both.
- **The scale is ordinal: lighter means less drought.** Since 2026-12-05 it follows the US Drought Monitor's pattern (pale, tan, orange, dark red) instead of green-to-red, so each step is darker than the one before. The previous colours failed the dataviz validator: moderate and severe were 7.5 apart for normal vision and 2.4 for deuteranopia (floor 15). The current set passes all-pairs separation: worst normal 18.4 (none↔moderate), worst colour-blind 16.8 (moderate↔severe, deutan). Re-check any change with the dataviz skill's `validate_palette.js --pairs all` and `--ordinal`.
- Labels sit beside the swatch in ink (#202923), never on top of the fill. If text must sit on a fill, it has to pass 4.5:1 for that fill: ink passes on none (12.14:1) and moderate (8.18:1) but not severe (4.20:1, large text only); white passes only on extreme (8.88:1). Map labels use ink with a white halo, which keeps them readable on every fill.
- None, moderate and missing fall below 3:1 against white. Every swatch carries a 1px `--line-strong` outline (4.97:1), which gives the shape a boundary that passes the non-text contrast check, and the text label carries the meaning. On the map, provinces have a dark outline for the same reason.
- Missing data is grey plus a 45° hatch (`hatch-missing` utility), so it reads as "no data" in greyscale and to colour-blind viewers, not as a fifth severity.

## Data state vocabulary

Every number says what kind of number it is. Use these words exactly.

| State | Meaning | How it shows |
|---|---|---|
| Observed | Measured rainfall or SPI-3 computed from it | Default styling, with the source named |
| Predicted | Model output for a future month | Labelled "Experimental outlook", kept visually apart from observed values |
| Synthetic | Generated demonstration data (`meta.is_synthetic`) | The "Demonstration data" badge (`DemoBadge`) in the top bar or the panel |
| Stale | Data older than the selected month expects | The freshness slot names the date; a "Stale" note in ink-muted |
| Missing | No value (SPI-3 `null`) | "No data" + grey hatch, never 0 |

Model agreement is not a confidence score. Do not present it as one.

## Type

- Geist for UI and Geist Mono for measurements, both through `next/font/google` (`--font-geist-sans`, `--font-geist-mono`).
- Numbers that are measurements (mm, SPI-3, ONI, dates in tables) use the `num` utility: Geist Mono with tabular numerals.
- Scale: 11px (tab labels, legal), 12px (meta), 14px (UI default), 15px (purpose lines), 24px (page title, semibold, -0.01em). Body measure stays at 65ch or less.

## Spacing and shape

- 4px grid. Use Tailwind steps (1 = 4px). Tight within a group (gap-2/3), generous between groups (gap-6+).
- Radius is 6px at most (`--radius: 0.375rem`); every Tailwind `rounded-*` up to `2xl` resolves to 6px or less. Swatches use 2px.
- Panels are white, 1px `--line` border, no shadow. Elevation is for popovers and sheets only.

## Layout

- ≥1024px: fixed 240px forest sidebar with the public nav and an "Administration" group.
- <1024px: a bottom tab bar with Dashboard, Monitoring, Predictions, Analytics, Evaluation and "More" (a bottom sheet with Methodology, Reports and Sign in).
- The top bar holds the province and month selects (state in the URL: `?province=PH-LEY&month=2025-11`), the data-freshness slot and the demo-data badge.

## Logo

The mark is a raindrop outline with a single level line across it: rain, and the sign or reading of it ("tigaman" is Waray for sign). The component is `LogoMark` (`components/brand/logo.tsx`); the favicon is `app/icon.svg`.

- One colour only, `currentColor`: white on forest, forest on light grounds. It must also work in black.
- Minimum size 16px. Keep the 2.25 stroke on the 24px grid; do not thin it.
- Clear space of at least half the mark's width on every side.
- Do not add gradients, shadows or extra lines, recolour it with severity colours, or redraw it as a filled drop.
- The wordmark is "TIGAMAN" in Geist semibold, letter-spacing 0.06em. Never use the old "Amihan" name.
