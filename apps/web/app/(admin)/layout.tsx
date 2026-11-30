import { Suspense } from "react";
import { AdminShell } from "@/components/shell/admin-shell";
import { OfflineBanner } from "@/components/shell/offline-banner";
import { UpdatePrompt } from "@/components/shell/update-prompt";

export default function AdminGroupLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense>
      <AdminShell>
        <OfflineBanner />
        {children}
      </AdminShell>
      <UpdatePrompt />
    </Suspense>
  );
}
