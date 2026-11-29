import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";

export const metadata: Metadata = { title: "Dashboard" };

export default function Page() {
  return <PageHeader title="Dashboard" purpose="Your province's drought status this month and the experimental outlook for next month." />;
}
