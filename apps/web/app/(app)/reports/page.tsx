import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";

export const metadata: Metadata = { title: "Reports" };

export default function Page() {
  return <PageHeader title="Reports" purpose="Export province summaries for a chosen month." />;
}
