import { Suspense } from "react";
import { OfflineBanner } from "@/components/shell/offline-banner";
import { UpdatePrompt } from "@/components/shell/update-prompt";
import { BottomNav } from "@/components/shell/bottom-nav";
import { TopBar } from "@/components/shell/top-bar";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense>
      <div className="flex min-h-dvh flex-col">
        <TopBar />
        <OfflineBanner />
        <main id="main" tabIndex={-1} className="flex-1 px-4 pt-6 pb-24 outline-none lg:px-6 lg:pb-10">{children}</main>
      </div>
      <BottomNav />
      <UpdatePrompt />
    </Suspense>
  );
}
