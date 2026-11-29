import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";

export const metadata: Metadata = { title: "Methodology" };

export default function Page() {
  return <PageHeader title="Methodology" purpose="How SPI-3 is computed, how drought classes are set, and where the data comes from." />;
}
