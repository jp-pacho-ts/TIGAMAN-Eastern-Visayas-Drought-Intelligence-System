import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";

export const metadata: Metadata = { title: "Administrator sign-in" };

export default function Page() {
  return <PageHeader title="Administrator sign-in" purpose="For the research team managing datasets and demonstration predictions." />;
}
