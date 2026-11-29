"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api";

/** GET /dashboard. province=null returns all six provinces' rows for the month (no prediction). */
export function useDashboard(province: string | null, month: string | null) {
  return useQuery({
    queryKey: ["dashboard", province, month],
    queryFn: () => apiGet("/api/v1/dashboard", { province, month }),
    placeholderData: keepPreviousData,
  });
}
