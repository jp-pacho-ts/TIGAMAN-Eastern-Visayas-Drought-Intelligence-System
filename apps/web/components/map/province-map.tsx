import "leaflet/dist/leaflet.css";
import L from "leaflet";
import type { Feature, FeatureCollection } from "geojson";
import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";
import { AttributionControl, GeoJSON, MapContainer, Marker, Pane, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import { signed } from "@/lib/format";
import { useLang } from "@/lib/i18n";
import { useTheme } from "@/lib/theme";
import { DICT, type Lang, severityText } from "@/lib/i18n-text";
import { severityFor } from "@/lib/severity";

import { BOUNDARY_CREDIT } from "./credit";
const HATCH_ID = "tig-hatch-missing";

export type MapProps = {
  boundaries: FeatureCollection;
  /** province code -> drought class (null = no data) */
  classes: Record<string, number | null | undefined>;
  selected: string | null;
  onSelect: (code: string) => void;
  monthText: string;
  /** provinces drawn faded because a filter excludes them */
  dimmed?: string[];
  /** province code -> observed SPI-3 and rainfall, shown on hover */
  details?: Record<string, { spi3: number | null; rainfall_mm: number | null }>;
};

/**
 * Major cities, for orientation. Drought is only computed per province, so a city shows its province's value.
 * `named`: the base map already prints this city's name at the region view, so the marker is a dot only.
 */
const CITIES: { name: string; province: string; at: [number, number]; named?: boolean }[] = [
  { name: "Tacloban", province: "PH-LEY", at: [11.244, 125.004], named: true },
  { name: "Ormoc", province: "PH-LEY", at: [11.006, 124.607], named: true },
  { name: "Baybay", province: "PH-LEY", at: [10.678, 124.8] },
  { name: "Maasin", province: "PH-SLE", at: [10.133, 124.845], named: true },
  { name: "Naval", province: "PH-BIL", at: [11.561, 124.396], named: true },
  { name: "Catbalogan", province: "PH-WSA", at: [11.775, 124.886], named: true },
  { name: "Calbayog", province: "PH-WSA", at: [12.067, 124.596] },
  { name: "Borongan", province: "PH-EAS", at: [11.608, 125.432], named: true },
  { name: "Catarman", province: "PH-NSA", at: [12.499, 124.638], named: true },
];

const cityIcon = (name: string, named?: boolean) =>
  L.divIcon({ className: "tig-city", html: `<span class="tig-city-dot"></span>${named ? "" : `<span>${name}</span>`}`, iconSize: [0, 0] });

const code = (f?: Feature) => String(f?.properties?.code ?? "");

type Details = MapProps["details"];

function droughtText(c: string, cls: number | null | undefined, details: Details, lang: Lang = "en") {
  const d = details?.[c];
  const parts = [severityText(lang, cls, severityFor(cls).label)];
  if (d?.spi3 != null) parts.push(`SPI-3 ${signed(d.spi3)}`);
  if (d?.rainfall_mm != null) parts.push(`${DICT[lang].rain} ${Math.round(d.rainfall_mm)} mm`);
  return parts.join(", ");
}

function tooltipText(f: Feature, cls: number | null | undefined, monthText: string, details?: Details, lang: Lang = "en") {
  return `${f.properties?.name}: ${droughtText(code(f), cls, details, lang)}, ${monthText}`;
}

/** Adds the grey hatch pattern to Leaflet's SVG once, so missing data reads as "no data" without colour. */
function ensureHatch(svg: SVGSVGElement | null | undefined) {
  if (!svg || svg.querySelector(`#${HATCH_ID}`)) return;
  const ns = "http://www.w3.org/2000/svg";
  const defs = document.createElementNS(ns, "defs");
  defs.innerHTML = `<pattern id="${HATCH_ID}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--severity-missing)"/><rect width="1.5" height="6" fill="rgb(255 255 255 / 0.75)"/></pattern>`;
  svg.prepend(defs);
}

/** Between these zooms we name every town; from TOWN_ZOOM_END the names-only base layer does it. */
const TOWN_ZOOM = 9;
const TOWN_ZOOM_END = 11;

/** Hand-placed label points where the computed centre lands on a city name. */
const LABEL_AT: Record<string, L.LatLngExpression> = { "PH-EAS": [11.95, 125.42] };

/** Label point: centre of a feature's largest polygon, so the label sits on the main island. */
function labelPoint(f: Feature): L.LatLng {
  const parts = (L.geoJSON(f).getLayers()[0] as L.Polygon).getLatLngs() as L.LatLng[][][];
  const rings = (Array.isArray(parts[0]?.[0]) ? parts : [parts]) as unknown as L.LatLng[][][];
  const largest = rings.reduce((a, b) => (area(b[0]) > area(a[0]) ? b : a));
  return L.latLngBounds(largest[0]).getCenter();
}

function ZoomWatch({ onZoom }: { onZoom: (z: number) => void }) {
  useMapEvents({ zoomend: (e) => onZoom(e.target.getZoom()) });
  return null;
}

/** Ctrl (or Cmd) + mouse wheel zooms at the pointer; a plain wheel still scrolls the page. */
function CtrlWheelZoom() {
  const map = useMap();
  useEffect(() => {
    const el = map.getContainer();
    const onWheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault(); // stop the browser's page zoom
      const delta = e.deltaY < 0 ? 1 : -1;
      map.setZoomAround(map.mouseEventToContainerPoint(e), map.getZoom() + delta);
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, [map]);
  return null;
}

function useTowns() {
  return useQuery({
    queryKey: ["boundaries", "municipalities"],
    queryFn: async (): Promise<FeatureCollection> => {
      const r = await fetch("/boundaries/eastern-visayas-municipalities.geojson");
      if (!r.ok) throw new Error("Town boundaries could not be loaded.");
      return r.json();
    },
    staleTime: Infinity,
  });
}

/** Rough planar area of a ring, only to pick a province's largest island. */
function area(ring: L.LatLng[]) {
  let a = 0;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) a += (ring[j].lng + ring[i].lng) * (ring[j].lat - ring[i].lat);
  return Math.abs(a);
}

export default function ProvinceMap({ boundaries, classes, selected, onSelect, monthText, dimmed = [], details }: MapProps) {
  const layerRef = useRef<L.GeoJSON>(null);
  const [zoom, setZoom] = useState(0);
  const towns = useTowns();
  const { lang, t } = useLang();
  const dark = useTheme()[0] === "dark";
  const latest = useRef({ classes, selected, onSelect, monthText, dimmed, details, lang });
  latest.current = { classes, selected, onSelect, monthText, dimmed, details, lang };
  const bounds = useMemo(() => L.geoJSON(boundaries).getBounds(), [boundaries]);
  const names = useMemo(
    () => Object.fromEntries(boundaries.features.map((f) => [code(f), String(f.properties?.name ?? "")])),
    [boundaries],
  );
  // Label points: centre of each province's largest polygon, so labels sit on the main island.
  const labels = useMemo(
    () =>
      boundaries.features.map((f) => ({ code: code(f), name: names[code(f)], at: LABEL_AT[code(f)] ?? labelPoint(f) })),
    [boundaries, names],
  );
  const townLabels = useMemo(
    () => (towns.data?.features ?? []).map((f) => ({ name: String(f.properties?.name ?? ""), at: labelPoint(f) })),
    [towns.data],
  );
  const showTowns = zoom >= TOWN_ZOOM && zoom < TOWN_ZOOM_END;
  const townStyle: L.PathOptions = { color: dark ? "#0A100E" : "#3F4A44", weight: 0.8, opacity: 0.55, fillColor: "#000", fillOpacity: 0 };

  const styleFor = (f?: Feature): L.PathOptions => {
    const s = severityFor(latest.current.classes[code(f)]);
    const isSel = code(f) === latest.current.selected;
    return {
      fillColor: s.key === "missing" ? `url(#${HATCH_ID})` : s.color,
      fillOpacity: latest.current.dimmed.includes(code(f)) ? 0.2 : 1,
      // Dark outline: pale classes (no drought, moderate) need an edge against the light base map.
      color: isSel ? (dark ? "#FFFFFF" : "#17382E") : dark ? "#0A100E" : "#3F4A44",
      weight: isSel ? 3 : 2.25, // heavier than town lines (0.8) so provinces still read as units
      opacity: isSel ? 1 : 0.85,
    };
  };

  // Restyle and retitle in place when the month or selection changes (keeps keyboard focus).
  useEffect(() => {
    layerRef.current?.eachLayer((l) => {
      const layer = l as L.Path & { feature: Feature };
      layer.setStyle(styleFor(layer.feature));
      const text = tooltipText(layer.feature, classes[code(layer.feature)], monthText, details, lang);
      layer.setTooltipContent(text);
      const el = layer.getElement();
      el?.setAttribute("aria-label", text);
      el?.setAttribute("aria-pressed", String(code(layer.feature) === selected));
      if (code(layer.feature) === selected) layer.bringToFront();
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classes, selected, monthText, dimmed.join(), details, lang, dark]);

  return (
    <MapContainer
      bounds={bounds}
      boundsOptions={{ padding: [12, 12] }}
      className={`tig-map size-full${zoom >= TOWN_ZOOM ? " tig-map-towns" : ""}`}
      scrollWheelZoom={false}
      attributionControl={false}
      zoomSnap={0.25}
      maxZoom={16}
    >
      {/* Base map without names, then a names-only layer above the drought fill so no label sits under the colour. */}
      <TileLayer
        url={`https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_${dark ? "Dark" : "Light"}_Gray_Base/MapServer/tile/{z}/{y}/{x}`}
        maxZoom={16}
        attribution="Base map and hillshade &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors"
      />
      {/* Terrain shading multiplied over the fill so the islands read as land, not flat shapes. */}
      <Pane name="hillshade" className="tig-hillshade" style={{ zIndex: 440, pointerEvents: "none" }}>
        <TileLayer
          url="https://server.arcgisonline.com/ArcGIS/rest/services/Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}"
          maxZoom={16}
          opacity={0.35}
        />
      </Pane>
      <Pane name="place-names" style={{ zIndex: 450, pointerEvents: "none" }}>
        <TileLayer
          url={`https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_${dark ? "Dark" : "Light"}_Gray_Reference/MapServer/tile/{z}/{y}/{x}`}
          maxZoom={16}
        />
      </Pane>
      <AttributionControl prefix='<a href="https://leafletjs.com">Leaflet</a>' />
      <GeoJSON
        ref={layerRef}
        data={boundaries}
        style={styleFor}
        onEachFeature={(f, layer) => {
          const path = layer as L.Polygon;
          path.bindTooltip(tooltipText(f, latest.current.classes[code(f)], latest.current.monthText, latest.current.details, latest.current.lang), {
            sticky: true,
            direction: "top",
            className: "tig-tooltip",
          });
          path.on("click", () => latest.current.onSelect(code(f)));
          path.on("add", () => {
            const el = path.getElement() as SVGPathElement | undefined;
            if (!el) return;
            ensureHatch(el.ownerSVGElement);
            el.setAttribute("tabindex", "0");
            el.setAttribute("role", "button");
            el.setAttribute("aria-label", tooltipText(f, latest.current.classes[code(f)], latest.current.monthText, latest.current.details, latest.current.lang));
            el.setAttribute("aria-pressed", String(code(f) === latest.current.selected));
            el.addEventListener("focus", () => path.openTooltip(path.getBounds().getCenter()));
            el.addEventListener("blur", () => path.closeTooltip());
            el.addEventListener("keydown", (e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                latest.current.onSelect(code(f));
              }
            });
          });
        }}
        attribution={BOUNDARY_CREDIT}
      />
      <ZoomWatch onZoom={setZoom} />
      <CtrlWheelZoom />
      {/* Town and city outlines. Drought is computed per province, so a town shows its province's value. */}
      {/* Always drawn above the province fill so every municipality is visible; hover lifts one out. */}
      {towns.data && (
        <GeoJSON
          key={dark ? "towns-dark" : "towns-light"}
          data={towns.data}
          style={townStyle}
          onEachFeature={(f, layer) => {
            const path = layer as L.Path;
            path.on("mouseover", () => {
              path.setStyle({ color: dark ? "#FFFFFF" : "#17382E", weight: 2.5, opacity: 1 });
              path.bringToFront();
            });
            path.on("mouseout", () => path.setStyle(townStyle));
            const prov = String(f.properties?.province ?? "");
            (layer as L.Path).bindTooltip(
              () =>
                `${f.properties?.name}, ${names[prov]}: ${droughtText(prov, latest.current.classes[prov], latest.current.details, latest.current.lang)} (${DICT[latest.current.lang].provinceValue}), ${latest.current.monthText}`,
              { sticky: true, direction: "top", className: "tig-tooltip" },
            );
            layer.on("click", () => latest.current.onSelect(prov));
          }}
        />
      )}
      {showTowns &&
        townLabels.map((l) => (
          <Marker
            key={`${l.name}-${l.at.lat}`}
            position={l.at}
            interactive={false}
            keyboard={false}
            icon={L.divIcon({ className: "tig-town-label", html: l.name, iconSize: [0, 0] })}
          />
        ))}
      {labels.map((l) => (
        <Marker
          key={l.code}
          position={l.at}
          interactive={false}
          keyboard={false}
          // Name plus drought level in words, so the map reads without hovering.
          icon={L.divIcon({
            className: "tig-province-label",
            html: `${l.name}<span class="tig-province-level">${severityText(lang, classes[l.code], severityFor(classes[l.code]).label)}</span>`,
            iconSize: [0, 0],
          })}
        />
      ))}
      {CITIES.map((c) => (
        <Marker key={c.name} position={c.at} icon={cityIcon(c.name, c.named)} keyboard={false}>
          <Tooltip direction="top" offset={[0, -6]} className="tig-tooltip">
            {`${t.cityIn(c.name, names[c.province])}: ${droughtText(c.province, classes[c.province], details, lang)}, ${monthText}`}
          </Tooltip>
        </Marker>
      ))}
    </MapContainer>
  );
}
