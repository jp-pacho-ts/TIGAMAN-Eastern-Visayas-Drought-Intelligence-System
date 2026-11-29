import type { Metadata } from "next";
import { PredictionsView } from "./predictions-view";

export const metadata: Metadata = { title: "Predictions" };

export default function Page() {
  return <PredictionsView />;
}
