---
name: TIGAMAN
description: Recognizing the signs before drought strikes. Province-level drought status and an experimental outlook for Eastern Visayas.
colors:
  forest: "#17382e"
  forest-2: "#426b57"
  forest-ink: "#c9d6ce"
  sidebar-accent: "#234a3d"
  sidebar-border: "#2c5244"
  ground: "#f5f6f2"
  surface: "#ffffff"
  ink: "#202923"
  ink-muted: "#66736b"
  line: "#dde3dd"
  line-strong: "#66736b"
  secondary-tint: "#e9ede8"
  muted-tint: "#eef1ed"
  outlook-ground: "#f3f6f1"
  map-sea: "#e9eef0"
  destructive: "#8e1f1f"
  severity-none: "#6e8f5e"
  severity-moderate: "#d9a32b"
  severity-severe: "#c2611f"
  severity-extreme: "#8e1f1f"
  severity-missing: "#a3a8a4"
typography:
  display:
    fontFamily: "Geist, ui-sans-serif, system-ui, sans-serif"
    fontSize: "2.25rem"
    fontWeight: 600
    lineHeight: "2.5rem"
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Geist, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: "2rem"
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Geist, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: "1.25rem"
  body-lead:
    fontFamily: "Geist, ui-sans-serif, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
  body:
    fontFamily: "Geist, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: "1.25rem"
  label:
    fontFamily: "Geist, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 500
    lineHeight: "1rem"
  micro:
    fontFamily: "Geist, ui-sans-serif, system-ui, sans-serif"
    fontSize: "11px"
    fontWeight: 500
    lineHeight: 1.4
  numeric:
    fontFamily: "Geist Mono, ui-monospace, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: "1.25rem"
    fontFeature: "\"tnum\" 1"
rounded:
  swatch: "2px"
  sm: "4px"
  md: "6px"
spacing:
  "1": "4px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "5": "20px"
  "6": "24px"
components:
  button-primary:
    backgroundColor: "{colors.forest}"
    textColor: "{colors.surface}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "0 10px"
    height: "32px"
  button-outline:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0 10px"
    height: "32px"
  button-outline-hover:
    backgroundColor: "{colors.muted-tint}"
  select-trigger:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "36px"
  panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "16px"
  panel-header:
    typography: "{typography.title}"
    padding: "12px 16px"
  status-band-observed:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "20px"
  outlook-panel:
    backgroundColor: "{colors.outlook-ground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "20px"
  sidebar:
    backgroundColor: "{colors.forest}"
    textColor: "{colors.surface}"
    width: "240px"
  sidebar-link:
    textColor: "{colors.forest-ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "36px"
  sidebar-link-active:
    backgroundColor: "{colors.sidebar-accent}"
    textColor: "{colors.surface}"
  bottom-tab:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-muted}"
    typography: "{typography.micro}"
    height: "56px"
  bottom-tab-active:
    textColor: "{colors.forest}"
  demo-badge:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.forest}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "0 8px"
    height: "24px"
  severity-swatch:
    rounded: "{rounded.swatch}"
    size: "12px"
---

# Design System: TIGAMAN

## Overview

**Creative North Star: "The Provincial Field Sheet"**

TIGAMAN reads like a well-kept government field sheet pinned to a forest-green board: a straight environmental GIS dashboard with nothing performed. A fixed forest sidebar frames a pale, slightly green ground; every piece of content sits on a white panel with a single 1px border and a 6px corner. The page answers first ("Leyte: Moderate drought, Nov 2025") in a large semibold line, then hands the region to the map and the province table. There are no KPI tiles, no hero, no gradients, glass or glow; the app opens straight into the dashboard.

Colour is rationed. The forest family is the frame and the action colour; everything else is ink on white. The four-step SPI-3 severity ramp plus a hatched grey for missing data is the only colour that means data, and it never appears without its text label. Numbers that are measurements are set in Geist Mono with tabular figures so columns align and read as instrument readings.

Density is moderate and calm: 14px UI text, 16px panel padding, 16px between panels and 24px between groups. Observed and predicted values are kept visually apart: observed sits on a solid white panel, the experimental outlook on a faintly tinted panel with a dashed forest border and a flask icon.

**Key Characteristics:**
- Forest sidebar, pale green-grey ground, white bordered panels; flat at rest.
- 6px maximum corner radius everywhere; 2px on swatches.
- Geist for words, Geist Mono tabular numerals for measurements.
- Severity is colour plus label, always; missing data is grey plus a 45° hatch.
- Observed is solid; experimental is dashed and tinted.
- Every figure carries its source, and synthetic data carries the "Demonstration data" badge.

## Colors

A muted forest-green institutional palette on near-white, with a warm four-step drought ramp held in reserve for data.

### Primary
- **Survey Forest** (forest): the sidebar, primary buttons, the brand mark on light grounds, the selected province outline on the map, and the active bottom tab. It is the frame, not a data colour.
- **Canopy Green** (forest-2): the focus ring, chart lines (rainfall and series), the dashed border and flask icon of the experimental outlook, and the demo badge's dashed outline.

### Secondary
- **Lichen** (forest-ink): secondary text and inactive nav icons on the forest sidebar (8.5:1 on forest). Also the text-selection highlight.
- **Understorey** (sidebar-accent): hover and active background of sidebar links.
- **Bark Seam** (sidebar-border): the divider above the sidebar disclaimer.

### Neutral
- **Field Paper** (ground): the page background behind every panel; also the outline button fill and map-control hover.
- **Sheet White** (surface): panels, the top bar (at 95% opacity), popovers, the bottom tab bar.
- **Field Ink** (ink): body text, values, table cells and severity labels (14.97:1 on white).
- **Pencil Grey** (ink-muted): secondary text, table headers, source lines, axis labels. Keep it at 12px or more on white and 14px or more on ground.
- **Ruled Line** (line): the 1px panel border, table row rules, chart grid. Decorative only (1.30:1); never the sole carrier of meaning.
- **Ruled Line, Strong** (line-strong): the 1px outline on every severity swatch and the map zoom control border, so low-contrast fills still pass 3:1 non-text contrast.
- **Wash** (secondary-tint) and **Hover Wash** (muted-tint): secondary-button fill and hover/loading fills.
- **Outlook Wash** (outlook-ground): the ground of the experimental outlook panel only.
- **Sea** (map-sea): the map's plain sea fill and its loading placeholder. No basemap tiles.
- **Alert Red** (destructive): error icons and destructive actions.

### Data: SPI-3 severity
- **No drought** (severity-none), **Moderate drought** (severity-moderate), **Severe drought** (severity-severe), **Extreme drought** (severity-extreme), **No data** (severity-missing plus hatch).
- The source of truth is `packages/contracts/drought-classes.json`; `apps/web/lib/severity.ts` injects them as `--severity-*` on `<html>`. The frontmatter mirrors those values; change the JSON, never the CSS.

### Named Rules
**The Data Colour Rule.** The severity ramp and the missing hatch are the only colours that mean data. Brand greens frame and act; they never encode a value.

**The Label Always Rule.** No swatch, map fill or chip appears on colour alone. Severity is the swatch plus its text label in Field Ink, beside the fill, never on top of it.

**The Outlined Swatch Rule.** Every severity swatch carries a 1px Ruled Line, Strong outline, because Moderate (2.28:1) and No data (2.42:1) fall below 3:1 on white. The contract colours are not adjusted to compensate.

## Typography

**Display Font:** Geist (with ui-sans-serif, system-ui)
**Body Font:** Geist
**Label/Mono Font:** Geist Mono (with ui-monospace), tabular numerals

**Character:** One neutral grotesque carries every word at a few closely spaced sizes; Geist Mono with tabular figures marks a number as a measurement. The pairing reads as a technical instrument rather than a publication.

### Hierarchy
- **Display** (600, 30px on mobile, 36px at 1024px and up, -0.01em): the observed status line in the status band ("Moderate drought", or "Eastern Visayas" for the region). One per page.
- **Headline** (600, 24px, -0.01em, balanced): page titles via the page header.
- **Title** (600, 14px): panel and section titles.
- **Body-lead** (400, 15px): the page purpose line and the plain-language status sentence. Measure 60 to 65ch.
- **Body** (400, 14px): the UI default: tables, nav, controls, explanations.
- **Label** (500 or 400, 12px): meta lines, source lines, table headers, `dt` labels, the demo badge.
- **Micro** (500, 11px): bottom tab labels, the sidebar subtitle and disclaimer, legal and attribution.
- **Numeric** (Geist Mono, tabular): every measurement: mm, SPI-3, ONI, counts, months in the month select and tables. Applied with the `num` utility at whatever size its context uses.

### Named Rules
**The Measured Number Rule.** A number that is a measurement is set in Geist Mono with tabular figures. Prose numbers and page titles stay in Geist.

**The One Big Line Rule.** Display size is reserved for the observed status. Nothing else on a page competes with it.

## Layout

- **Shell:** at 1024px and up, a fixed 240px forest sidebar on the left and the content column offset by 240px. Below 1024px the sidebar is replaced by a fixed 56px bottom tab bar (five tabs plus "More", which opens a bottom sheet), and content gets 96px bottom padding to clear it.
- **Top bar:** sticky, white at 95% with a 1px bottom rule, at least 56px tall. It holds the province and month selects (state in the URL), then, pushed right, connection status, data freshness and the demo badge. Below 640px the selects wrap to their own full-width row.
- **Content:** 16px side padding, 24px at 1024px and up; 24px top padding.
- **Dashboard grid:** two rows of a 3fr / 2fr split at 1024px and up (observed status beside the outlook; map beside the provinces panel), single column below. Map is 360px tall on mobile and at least 480px on desktop, stretching to the panel beside it.
- **Rhythm:** a 4px grid. 8 to 12px inside a group, 16px between panels in a row, 24px between groups. Panel padding 16px; status band 16px, 20px at 1024px and up.

## Elevation & Depth

Flat by default. Depth comes from tonal layering (forest frame, Field Paper ground, white panels) and 1px ruled borders, not shadow. Shadows appear only on things that float above the page.

### Shadow Vocabulary
- **Map tooltip** (`box-shadow: 0 2px 8px rgb(32 41 35 / 0.12)`): province hover tooltips on the map.
- **Floating notice** (`box-shadow: 0 4px 16px rgb(23 56 46 / 0.14)`): the service-worker update prompt.
- **Popover** (shadcn `shadow-md` plus a 1px ink ring at 10%): select menus.
- **Sheet** (shadcn `shadow-lg`): the mobile "More" bottom sheet.

### Named Rules
**The Flat Panel Rule.** Panels, the status band, the map frame and the top bar carry no shadow. Elevation belongs to popovers, tooltips, sheets and the update prompt only.

## Shapes

Gently squared: a 6px radius is the maximum anywhere, and every Tailwind `rounded-*` up to `2xl` resolves to 6px or less. Severity swatches use 2px (the large status swatch 3px). Containers are drawn with a single 1px Ruled Line border. The dashed border is reserved for states that are not observation: the experimental outlook, the demo-data badge and empty states. The bottom sheet rounds only its top corners (6px). Small status dots in admin views are the one round form.

### Named Rules
**The Dashed Means Not-Observed Rule.** A dashed border marks something that is not a measured observation: an experimental prediction, synthetic data or an empty slot. Observed data always sits inside a solid border.

## Components

### Buttons
Quiet and compact; the forest fill is kept for the one primary action.
- **Shape:** gently squared (6px), 32px tall default, 36px large.
- **Primary:** Survey Forest fill, white 14px medium text, 10px side padding; hover lightens to 80% opacity; 1px press nudge.
- **Outline:** Field Paper fill with a Ruled Line border, Field Ink text; hover to Hover Wash.
- **Ghost / Secondary:** transparent or Wash fill, hover to Hover Wash.
- **Retry (inline):** an outline button with a 14px rotate icon, used inside error states and the top bar.
- **Focus:** a 2px Canopy Green outline at 2px offset (global `:focus-visible`); white on the forest sidebar.

### Chips (Demo-data badge)
- **Style:** white fill, 1px dashed Canopy Green border, Survey Forest 12px medium text, a 14px flask icon, 24px tall, 6px radius. Text reads "Demonstration data".
- **State:** shown whenever an API response has `meta.is_synthetic`; absent otherwise. It appears in the top bar and in the source line of the observed panel.

### Cards / Containers (Panel)
- **Corner Style:** 6px.
- **Background:** Sheet White on Field Paper.
- **Shadow Strategy:** none (The Flat Panel Rule).
- **Border:** 1px Ruled Line.
- **Internal Padding:** 16px; an optional header row (12px by 16px) with a 14px semibold title, an optional right-aligned action, and a 1px rule beneath.
- **Loading / Error / Empty:** same frame. Loading pulses only the fill so the label keeps full contrast (and stops under reduced motion); error shows a red alert icon, the message and Retry; empty uses a dashed border.

### Inputs / Fields (Select)
- **Style:** 36px tall, white fill, 1px Ruled Line border, 6px radius, 12px side padding, 14px Field Ink text, no shadow; a muted chevron. The month select sets its value in Geist Mono.
- **Hover:** border darkens toward Ruled Line, Strong.
- **Focus:** the global Canopy Green ring.
- **Menu:** a white popover, 6px radius, popover shadow, 100ms fade and zoom.

### Navigation
- **Sidebar (1024px and up):** Survey Forest, 240px. Logo mark plus "TIGAMAN" wordmark (15px semibold, 0.06em tracking) and an 11px Lichen subtitle. Links are 36px rows, 6px radius, 14px medium Lichen text with 16px line icons at 1.75 stroke; hover and active use the Understorey fill with white text and icon; active sets `aria-current="page"`. Admin links sit under a small "Administration" group heading (11px, 0.08em, uppercase, Lichen). A 11px disclaimer closes the column above a Bark Seam rule.
- **Bottom tabs (below 1024px):** white bar with a top rule, 56px tabs, 20px icons over 11px labels in Pencil Grey; active turns Survey Forest and thickens the icon stroke to 2.25. "More" opens a bottom sheet of 48px rows at 15px.
- Navigation keeps `province` and `month` in the URL across public pages.

### Severity Label (signature)
A 12px swatch (2px radius, 1px strong outline, hatch for missing) followed by its label in Field Ink, 8px apart. It is the only way severity is drawn in text contexts: tables, legends, the outlook and counts. The status band uses a 28px swatch beside the display line.

### Status Band (signature)
Two panels in a 3fr / 2fr row. Left, the observed panel: title "Observed in <month>", the display-size severity line with its large swatch, the plain-language sentence, then a ruled source line (source, ENSO phase with ONI in mono, demo badge). Right, the outlook panel: Outlook Wash ground, dashed Canopy Green border at 60%, flask icon, "Experimental outlook for <month>", a not-an-official-forecast note, both model outputs as severity labels, and an agreement line stating that agreement is not confidence.

### Choropleth Map and Province Table (signature)
A Leaflet map on a plain Sea fill with no tiles; provinces filled with their severity colour (missing uses an SVG hatch), 1px white outlines, the selected province drawn with a 3px Survey Forest outline. The legend sits in a ruled figcaption below the map and lists every class plus No data. The province table beside it is the accessible equivalent: name, severity label, SPI-3 and rainfall in mono, right-aligned; the selected row takes a 7% forest tint and a semibold forest name. Missing values show an en dash, never 0.

### Charts
Recharts lines in Canopy Green at 2px, no dots, a 4px active dot with a white ring, no animation. Grid and axis lines in Ruled Line, axis text 11px Pencil Grey, threshold reference lines in Pencil Grey at 50%.

## Do's and Don'ts

### Do:
- **Do** pair every severity colour with its text label, and outline every swatch with the strong line.
- **Do** show missing data as grey plus the 45° hatch and the words "No data", never as 0 or No drought.
- **Do** set measurements in Geist Mono tabular numerals with the `num` utility.
- **Do** put content on white panels with a 1px Ruled Line border and at most a 6px radius.
- **Do** keep the experimental outlook visually apart from observed values: tinted ground, dashed border, flask icon, the word "Experimental".
- **Do** name the source under every observed figure and show the "Demonstration data" badge whenever `meta.is_synthetic` is true.
- **Do** use the Tailwind token names (`bg-forest`, `text-ink-muted`, `border-line`) rather than raw hex.

### Don't:
- **Don't** use gradients, glass, glow or hero sections; the app opens straight into the dashboard.
- **Don't** build rows of KPI tiles; the selected province's plain-language status leads.
- **Don't** use brand greens, or any colour outside the severity ramp, to encode a data value.
- **Don't** put a shadow on a panel; shadows are for floating layers only.
- **Don't** exceed a 6px corner radius or use pill shapes for containers, buttons or badges.
- **Don't** rely on the 1px Ruled Line alone to carry meaning; it is 1.30:1.
- **Don't** present model agreement as a confidence score.
- **Don't** recolour the logo with severity colours, add effects to it, or use the old "Amihan" name.
