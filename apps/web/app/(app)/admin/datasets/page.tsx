import type { Metadata } from "next";
import { DatasetsView } from "./datasets-view";

export const metadata: Metadata = { title: "Datasets" };

export default function Page() {
  return <DatasetsView />;
}
