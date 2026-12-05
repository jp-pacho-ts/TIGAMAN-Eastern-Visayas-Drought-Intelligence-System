import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DroughtProbability } from "@/components/drought-probability";

const reply = (data: unknown) =>
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response(JSON.stringify({ data, meta: { is_synthetic: false, data_sources: [] } }), { status: 200 })),
  );
const ui = () =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <DroughtProbability province="PH-NSA" month="2026-10" />
    </QueryClientProvider>,
  );
const base = { warning_cutoff: 0.3, method: "m", reason: null };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("DroughtProbability", () => {
  it("shows the probability, each class with its label, and the warning", async () => {
    reply({
      ...base,
      status: "available",
      items: [
        {
          province: "PH-NSA",
          observation_month: "2026-10",
          forecast_month: "2026-11",
          drought_probability: 0.33,
          class_probabilities: [0.67, 0.19, 0.11, 0.03],
          spi3_p10: -1.8,
          spi3_median: -0.6,
          spi3_p90: 0.4,
          warning: true,
        },
      ],
    });
    ui();
    expect(await screen.findByText("33%")).toBeInTheDocument();
    for (const label of ["No drought", "Moderate drought", "Severe drought", "Extreme drought"]) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
    expect(screen.getByText("67%")).toBeInTheDocument();
    expect(screen.getByText(/Above the 30% warning level/)).toBeInTheDocument();
  });

  it("renders nothing when the outlook is unavailable", async () => {
    reply({ ...base, status: "unavailable", items: [] });
    const { container } = ui();
    await new Promise((r) => setTimeout(r, 50));
    expect(container).toBeEmptyDOMElement();
  });
});
