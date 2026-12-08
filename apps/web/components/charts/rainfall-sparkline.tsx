"use client";

import { Line, LineChart, Tooltip, YAxis } from "recharts";
import { monthLabel } from "@/lib/format";

type Point = { observation_month: string; rainfall_mm: number | null };

/** Single-series trend: no legend, title names it; the last value is labelled. */
export function RainfallSparkline({ points, title }: { points: Point[]; title: string }) {
  const last = [...points].reverse().find((p) => p.rainfall_mm != null);
  if (!points.length) return null;
  return (
    <figure>
      <figcaption className="flex items-baseline justify-between gap-3 text-xs text-ink-muted">
        <span>{title}</span>
        {last && (
          <span>
            <span className="num text-sm font-medium text-ink">{Math.round(last.rainfall_mm!)} mm</span> in {monthLabel(last.observation_month, "short")}
          </span>
        )}
      </figcaption>
      <LineChart responsive data={points} style={{ width: "100%", height: 64 }} margin={{ top: 6, right: 6, bottom: 2, left: 6 }} title={title}>
        <YAxis hide domain={[0, "dataMax"]} />
        <Tooltip
          cursor={{ stroke: "var(--line)" }}
          content={({ active, payload }) => {
            const p = active && payload?.[0]?.payload as Point | undefined;
            if (!p) return null;
            return (
              <div className="tig-tooltip bg-surface">
                <span className="num font-medium">{p.rainfall_mm == null ? "No data" : `${Math.round(p.rainfall_mm)} mm`}</span>{" "}
                <span className="text-ink-muted">{monthLabel(p.observation_month, "short")}</span>
              </div>
            );
          }}
        />
        <Line dataKey="rainfall_mm" stroke="var(--forest)" strokeWidth={2} dot={false} activeDot={{ r: 4, stroke: "var(--surface)", strokeWidth: 2 }} connectNulls={false} isAnimationActive={false} />
      </LineChart>
      <p className="flex justify-between text-[11px] text-ink-muted num">
        <span>{monthLabel(points[0].observation_month, "short")}</span>
        <span>{monthLabel(points[points.length - 1].observation_month, "short")}</span>
      </p>
    </figure>
  );
}
