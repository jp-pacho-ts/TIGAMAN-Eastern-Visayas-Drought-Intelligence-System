import type { Metadata } from "next";
import { OverviewView } from "./overview-view";

export const metadata: Metadata = { title: "Administration" };

export default function Page() {
  return <OverviewView />;
}
