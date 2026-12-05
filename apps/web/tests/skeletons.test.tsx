import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { DashboardSkeleton } from "@/components/skeletons";
import { LoadingBlock } from "@/components/states";

afterEach(cleanup);

describe("skeletons", () => {
  it("announce what is loading while the shapes stay silent", () => {
    render(<DashboardSkeleton label="Loading this month's drought status…" />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading this month's drought status…");
    expect(screen.getByRole("status")).toHaveAttribute("aria-busy", "true");
  });

  it("keep LoadingBlock's label for every other page", () => {
    render(<LoadingBlock label="Loading activity…" />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading activity…");
  });
});
