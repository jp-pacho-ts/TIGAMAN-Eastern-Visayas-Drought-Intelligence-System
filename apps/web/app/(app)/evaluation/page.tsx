import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";

export const metadata: Metadata = { title: "Evaluation" };

export default function Page() {
  return <PageHeader title="Evaluation" purpose="How well the models performed on held-out data, and the status of each model." />;
}
