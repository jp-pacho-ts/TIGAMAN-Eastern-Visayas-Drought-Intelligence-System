"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { ADMIN_PAGE_SIZE, NO_STORE, Pager, fmtDateTime, td, th } from "@/components/admin/admin-kit";
import { AdminError } from "@/components/admin/admin-states";
import { EmptyState, LoadingBlock, Panel } from "@/components/states";
import { apiGet } from "@/lib/api";

export const ACTIVITY_PATH = "/api/v1/admin/activity";

// Shows metadata as "key: value" pairs; the API already strips password fields.
export function describeMetadata(metadata: Record<string, unknown>): string {
  return Object.entries(metadata)
    .map(([k, v]) => `${k}: ${typeof v === "object" && v !== null ? JSON.stringify(v) : String(v)}`)
    .join(" · ");
}

export function ActivityView() {
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["admin", "activity", page, ADMIN_PAGE_SIZE],
    queryFn: () => apiGet(ACTIVITY_PATH, { page, page_size: ADMIN_PAGE_SIZE }, NO_STORE),
  });
  return (
    <Panel title="Activity log">
      {q.isError ? (
        <AdminError error={q.error} onRetry={() => q.refetch()} />
      ) : !q.data ? (
        <LoadingBlock label="Loading activity…" />
      ) : q.data.meta.total === 0 ? (
        <EmptyState title="No activity yet">Sign-ins, imports and prediction runs appear here.</EmptyState>
      ) : (
        <>
          <div className="overflow-x-auto rounded-md focus-visible:outline-2 focus-visible:outline-forest-2" tabIndex={0} role="region" aria-label="Table, scrolls sideways on small screens">
            <table className="w-full min-w-[600px] text-sm">
              <caption className="sr-only">Administrative activity, newest first</caption>
              <thead>
                <tr className="border-b border-line">
                  <th scope="col" className={th}>When</th>
                  <th scope="col" className={th}>Action</th>
                  <th scope="col" className={th}>User</th>
                  <th scope="col" className={th}>Details</th>
                </tr>
              </thead>
              <tbody>
                {q.data.data.map((a) => (
                  <tr key={a.id} className="border-b border-line last:border-0">
                    <td className={`${td} num whitespace-nowrap`}>{fmtDateTime(a.created_at)}</td>
                    <td className={`${td} whitespace-nowrap`}>{a.action}</td>
                    <td className={td}>{a.user_email ?? "—"}</td>
                    <td className={`${td} text-ink-muted break-words`}>{describeMetadata(a.metadata)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager page={page} total={q.data.meta.total} onPage={setPage} label="Activity" />
        </>
      )}
    </Panel>
  );
}
