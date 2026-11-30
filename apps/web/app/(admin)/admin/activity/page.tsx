import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { ActivityView } from "./activity-view";

export const metadata: Metadata = { title: "Activity" };

export default function Page() {
  return (
    <>
      <PageHeader title="Activity" purpose="Who signed in, imported data or generated predictions, and when." />
      <ActivityView />
    </>
  );
}
