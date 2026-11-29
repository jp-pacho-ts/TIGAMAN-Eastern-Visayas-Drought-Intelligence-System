import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";

export const metadata: Metadata = { title: "Predictions" };

export default function Page() {
  return <PageHeader title="Predictions" purpose="Experimental one-month-ahead drought outlook from the Decision Tree and KNN models." />;
}
