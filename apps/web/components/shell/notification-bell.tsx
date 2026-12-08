"use client";

import { Popover } from "@base-ui/react/popover";
import { useQuery } from "@tanstack/react-query";
import { Bell } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { NO_STORE } from "@/components/admin/admin-kit";
import { useProvinceNames } from "@/components/map/choropleth";
import { useDashboard } from "@/hooks/use-dashboard";
import { useSession } from "@/hooks/use-session";
import { apiGet } from "@/lib/api";
import { type Notice, adminNotices, markSeen, publicNotices, readSeen } from "@/lib/notifications";
import { cn } from "@/lib/utils";

const KIND_LABEL: Record<Notice["kind"], string> = { drought: "Drought", outlook: "Outlook", data: "Data", admin: "Admin" };

/** Header bell. scope "admin" adds activity-log events; public notices come from the latest dashboard data. */
export function NotificationBell({ scope = "public" }: { scope?: "public" | "admin" }) {
  const latest = useDashboard(null, null);
  const names = useProvinceNames();
  const { isAdmin } = useSession();
  const activity = useQuery({
    queryKey: ["admin", "activity", "notices"],
    enabled: scope === "admin" && isAdmin,
    queryFn: () => apiGet("/api/v1/admin/activity", { page: 1, page_size: 50 }, NO_STORE),
  });
  const d = latest.data?.data;
  const notices = [
    ...(scope === "admin" ? adminNotices(activity.data?.data ?? []) : []),
    ...publicNotices(d?.climate ?? [], d?.predictions ?? [], names, d?.available_months?.[0]),
  ];

  const [seen, setSeen] = useState<Set<string>>(new Set());
  useEffect(() => setSeen(readSeen()), []);
  const unread = notices.filter((n) => !seen.has(n.id)).length;

  return (
    <Popover.Root
      onOpenChange={(open) => {
        if (!open && notices.length) {
          markSeen(notices.map((n) => n.id));
          setSeen(readSeen());
        }
      }}
    >
      <Popover.Trigger
        aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"}
        className="relative inline-flex size-9 items-center justify-center rounded-md border border-line bg-surface text-ink hover:bg-muted focus-visible:outline-2 focus-visible:outline-forest-2"
      >
        <Bell aria-hidden className="size-4" strokeWidth={1.75} />
        {unread > 0 && (
          <span aria-hidden className="num absolute -top-1 -right-1 min-w-4 rounded-full bg-forest px-1 text-[10px] leading-4 font-semibold text-on-forest">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Positioner sideOffset={8} align="end" className="z-50">
          <Popover.Popup className="w-[min(22rem,calc(100vw-2rem))] rounded-md border border-line bg-surface shadow-md outline-none">
            <Popover.Title className="border-b border-line px-4 py-3 text-sm font-semibold text-ink">Notifications</Popover.Title>
            {notices.length === 0 ? (
              <p className="px-4 py-6 text-sm text-ink-muted">{latest.isPending ? "Loading…" : "Nothing new. No province is in drought."}</p>
            ) : (
              <ul className="max-h-96 overflow-y-auto py-1">
                {notices.map((n) => (
                  <li key={n.id}>
                    <Popover.Close
                      render={<Link href={n.href ?? "#"} />}
                      className={cn("block px-4 py-2.5 hover:bg-muted focus-visible:bg-muted focus-visible:outline-none", !seen.has(n.id) && "bg-ground")}
                    >
                      <span className="flex items-baseline justify-between gap-3">
                        <span className="text-sm font-medium text-ink">{n.title}</span>
                        <span className="shrink-0 text-xs text-ink-muted">{KIND_LABEL[n.kind]}</span>
                      </span>
                      <span className="mt-0.5 block text-xs text-ink-muted">{n.body}</span>
                    </Popover.Close>
                  </li>
                ))}
              </ul>
            )}
            {latest.data?.meta.is_synthetic && <p className="border-t border-line px-4 py-2 text-xs text-ink-muted">Based on demonstration data.</p>}
          </Popover.Popup>
        </Popover.Positioner>
      </Popover.Portal>
    </Popover.Root>
  );
}
