import type { Metadata } from "next";
import { PredictionsAdminView } from "./predictions-admin-view";

export const metadata: Metadata = { title: "Admin predictions" };

export default function Page() {
  return <PredictionsAdminView />;
}
