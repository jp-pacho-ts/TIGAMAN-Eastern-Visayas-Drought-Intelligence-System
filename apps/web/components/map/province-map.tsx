import "leaflet/dist/leaflet.css";
import L from "leaflet";
import type { Feature, FeatureCollection } from "geojson";
import { useEffect, useMemo, useRef } from "react";
import { AttributionControl, GeoJSON, MapContainer } from "react-leaflet";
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
};

const code = (f?: Feature) => String(f?.properties?.code ?? "");

function tooltipText(f: Feature, cls: number | null | undefined, monthText: string) {
  return `${f.properties?.name}: ${severityFor(cls).label}, ${monthText}`;
}

/** Adds the grey hatch pattern to Leaflet's SVG once, so missing data reads as "no data" without colour. */
function ensureHatch(svg: SVGSVGElement | null | undefined) {
  if (!svg || svg.querySelector(`#${HATCH_ID}`)) return;
  const ns = "http://www.w3.org/2000/svg";
  const defs = document.createElementNS(ns, "defs");
  defs.innerHTML = `<pattern id="${HATCH_ID}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--severity-missing)"/><rect width="1.5" height="6" fill="rgb(255 255 255 / 0.75)"/></pattern>`;
  svg.prepend(defs);
}

export default function ProvinceMap({ boundaries, classes, selected, onSelect, monthText, dimmed = [] }: MapProps) {
  const layerRef = useRef<L.GeoJSON>(null);
  const latest = useRef({ classes, selected, onSelect, monthText, dimmed });
  latest.current = { classes, selected, onSelect, monthText, dimmed };
  const bounds = useMemo(() => L.geoJSON(boundaries).getBounds(), [boundaries]);

  const styleFor = (f?: Feature): L.PathOptions => {
    const s = severityFor(latest.current.classes[code(f)]);
    const isSel = code(f) === latest.current.selected;
    return {
      fillColor: s.key === "missing" ? `url(#${HATCH_ID})` : s.color,
      fillOpacity: latest.current.dimmed.includes(code(f)) ? 0.2 : 1,
      color: isSel ? "#17382E" : "#FFFFFF",
      weight: isSel ? 3 : 1,
    };
  };

  // Restyle and retitle in place when the month or selection changes (keeps keyboard focus).
  useEffect(() => {
    layerRef.current?.eachLayer((l) => {
      const layer = l as L.Path & { feature: Feature };
      layer.setStyle(styleFor(layer.feature));
      const text = tooltipText(layer.feature, classes[code(layer.feature)], monthText);
      layer.setTooltipContent(text);
      const el = layer.getElement();
      el?.setAttribute("aria-label", text);
      el?.setAttribute("aria-pressed", String(code(layer.feature) === selected));
      if (code(layer.feature) === selected) layer.bringToFront();
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classes, selected, monthText, dimmed.join()]);

  return (
    <MapContainer
      bounds={bounds}
      boundsOptions={{ padding: [12, 12] }}
      className="tig-map size-full"
      scrollWheelZoom={false}
      attributionControl={false}
      zoomSnap={0.25}
    >
      <AttributionControl prefix='<a href="https://leafletjs.com">Leaflet</a>' />
      <GeoJSON
        ref={layerRef}
        data={boundaries}
        style={styleFor}
        onEachFeature={(f, layer) => {
          const path = layer as L.Polygon;
          path.bindTooltip(tooltipText(f, latest.current.classes[code(f)], latest.current.monthText), {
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
            el.setAttribute("aria-label", tooltipText(f, latest.current.classes[code(f)], latest.current.monthText));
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
    </MapContainer>
  );
}
