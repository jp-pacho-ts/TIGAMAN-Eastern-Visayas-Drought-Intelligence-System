import { CloudOff } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { LogoMark } from "@/components/brand/logo";

export const metadata: Metadata = { title: "Offline" };

/** Service worker fallback for pages that were never saved on this device. Admin pages also land here offline. */
export default function OfflinePage() {
  return (
    <main className="flex min-h-dvh items-center justify-center bg-ground px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 flex items-center gap-2 text-forest">
          <LogoMark className="size-6" />
          <span className="text-sm font-semibold tracking-[0.06em]">TIGAMAN</span>
        </div>
        <h1 className="flex items-center gap-2 text-2xl font-semibold text-ink">
          <CloudOff aria-hidden className="size-6 shrink-0" />
          You are offline
        </h1>
        <p className="mt-3 text-base text-ink">
          This page has not been saved on this device, so it cannot open without a connection.
        </p>
        <p className="mt-2 text-sm text-ink-muted">
          Pages you opened while online, such as the dashboard, still open offline with the data saved at that time. Administration
          always needs a connection.
        </p>
        <Link
          href="/dashboard"
          className="mt-6 inline-flex h-10 items-center rounded-md bg-forest px-4 text-sm font-medium text-on-forest hover:bg-forest-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest-2"
        >
          Open saved dashboard
        </Link>
      </div>
    </main>
  );
}
