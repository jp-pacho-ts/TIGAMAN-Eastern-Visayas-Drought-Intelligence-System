import { Suspense } from "react";
import { OfflineBanner } from "@/components/shell/offline-banner";
import { UpdatePrompt } from "@/components/shell/update-prompt";
import { BottomNav } from "@/components/shell/bottom-nav";
import { Sidebar } from "@/components/shell/sidebar";
import { TopBar } from "@/components/shell/top-bar";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense>
      <Sidebar />
      <div className="flex min-h-dvh flex-col lg:pl-60 print:pl-0">
        <TopBar />
        <OfflineBanner />
        <main className="flex-1 px-4 pt-6 pb-24 lg:px-6 lg:pb-10">{children}</main>
      </div>
      <BottomNav />
      <UpdatePrompt />
    </Suspense>
  );
}
