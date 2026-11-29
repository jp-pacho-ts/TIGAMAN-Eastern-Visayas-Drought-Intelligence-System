import type { paths } from "@tigaman/contracts/api";
import { EmptyState } from "@/components/states";

export const ACTIVITY_PATH = "/api/v1/admin/activity";

// Typed from the generated contract: once the backend adds the route and types are regenerated,
// this line stops compiling, which is the cue to build the real activity table here.
const AVAILABLE: "/api/v1/admin/activity" extends keyof paths ? true : false = false;

export function activityEndpointAvailable(): boolean {
  return AVAILABLE;
}

export function ActivityView() {
  return (
    <EmptyState title="Activity log endpoint not available yet">
      <p className="max-w-[65ch]">
        The API records sign-ins, dataset validations and imports, and prediction runs, but it does not yet expose them.
        This page will list them once <code className="num text-ink">GET {ACTIVITY_PATH}</code> is added to the API contract.
      </p>
    </EmptyState>
  );
}
