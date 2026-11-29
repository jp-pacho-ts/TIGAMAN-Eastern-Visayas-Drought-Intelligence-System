import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";

export const metadata: Metadata = { title: "Monitoring" };

export default function Page() {
  return <PageHeader title="Monitoring" purpose="Observed monthly rainfall and SPI-3 drought severity for each province." />;
}
