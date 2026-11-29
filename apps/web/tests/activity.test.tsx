import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ActivityView, activityEndpointAvailable } from "@/app/(app)/admin/activity/activity-view";

describe("activity", () => {
  it("knows the contract has no activity endpoint yet", () => {
    expect(activityEndpointAvailable()).toBe(false);
  });
  it("shows the endpoint-unavailable state", () => {
    render(<ActivityView />);
    expect(screen.getByText("Activity log endpoint not available yet")).toBeInTheDocument();
    expect(screen.getByText(/GET \/api\/v1\/admin\/activity/)).toBeInTheDocument();
  });
});
