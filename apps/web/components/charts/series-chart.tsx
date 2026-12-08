"use client";

import { CartesianGrid, Line, LineChart, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";
import { monthLabel, signed } from "@/lib/format";

export type SeriesPoint = { month: string; value: number | null };
type Ref = { y: number; label: string };

const AXIS = { fontSize: 11, fill: "var(--ink-muted)" };

/** One series over time, one y-axis, hairline grid, crosshair tooltip. */
export function SeriesChart({
  points,
  title,
  unit,
  refs = [],
  height = 220,
  domain,
  ticks,
  format = (v: number) => signed(v),
}: {
  points: SeriesPoint[];
  title: string;
  unit?: string;
  refs?: Ref[];
  height?: number;
  domain?: [number | string, number | string];
  ticks?: number[];
  format?: (v: number) => string;
}) {
  return (
    <LineChart responsive data={points} style={{ width: "100%", height }} margin={{ top: 8, right: refs.some((r) => r.label) ? 84 : 12, bottom: 0, left: 0 }} title={title}>
      <CartesianGrid stroke="var(--line)" vertical={false} />
      <XAxis
        dataKey="month"
        tick={AXIS}
        tickLine={false}
        axisLine={{ stroke: "var(--line)" }}
        tickFormatter={(m: string) => monthLabel(m, "short")}
        minTickGap={28}
      />
      <YAxis tick={AXIS} tickLine={false} axisLine={false} width={44} domain={domain ?? ["auto", "auto"]} ticks={ticks} allowDataOverflow tickFormatter={(v: number) => format(v)} />
      {refs.map((r) => (
        <ReferenceLine key={r.y} y={r.y} stroke="var(--ink-muted)" strokeOpacity={0.5} label={{ value: r.label, position: "right", fontSize: 10, fill: "var(--ink-muted)" }} />
      ))}
      <Tooltip
        cursor={{ stroke: "var(--ink-muted)", strokeWidth: 1 }}
        content={({ active, payload }) => {
          const p = active ? (payload?.[0]?.payload as SeriesPoint | undefined) : undefined;
          if (!p) return null;
          return (
            <div className="tig-tooltip bg-surface">
              <span className="num font-medium">{p.value == null ? "No data" : `${format(p.value)}${unit ? ` ${unit}` : ""}`}</span>{" "}
              <span className="text-ink-muted">{monthLabel(p.month, "short")}</span>
            </div>
          );
        }}
      />
      <Line dataKey="value" stroke="var(--forest)" strokeWidth={2} dot={false} activeDot={{ r: 4, stroke: "var(--surface)", strokeWidth: 2 }} isAnimationActive={false} />
    </LineChart>
  );
}
