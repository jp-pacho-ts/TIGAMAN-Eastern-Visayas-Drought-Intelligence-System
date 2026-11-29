import type { Metadata } from "next";
import { EvaluationView } from "./evaluation-view";

export const metadata: Metadata = { title: "Evaluation" };

export default function Page() {
  return <EvaluationView />;
}
