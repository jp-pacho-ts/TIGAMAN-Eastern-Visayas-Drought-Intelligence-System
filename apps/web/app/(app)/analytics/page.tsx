import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";

export const metadata: Metadata = { title: "Analytics" };

export default function Page() {
  return <PageHeader title="Analytics" purpose="Rainfall, SPI-3 and ENSO (ONI) trends over time, compared across provinces." />;
}
