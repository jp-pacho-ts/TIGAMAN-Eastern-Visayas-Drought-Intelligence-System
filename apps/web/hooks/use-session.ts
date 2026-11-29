"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { ApiError, apiGet, apiPost } from "@/lib/api";

export const SESSION_KEY = ["session"];

/** GET /auth/me. A 401 means signed out (user null), not an error. */
export function useSession() {
  const q = useQuery({
    queryKey: SESSION_KEY,
    queryFn: async () => {
      try {
        return (await apiGet("/api/v1/auth/me", undefined, { cache: "no-store" })).data.user;
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null;
        throw e;
      }
    },
    retry: false,
    staleTime: 60_000,
  });
  const user = q.data ?? null;
  return { user, isAdmin: user?.role === "admin", isLoading: q.isLoading, error: q.error };
}

export function useLogout() {
  const client = useQueryClient();
  const router = useRouter();
  return useMutation({
    mutationFn: () => apiPost("/api/v1/auth/logout"),
    onSettled: () => {
      client.removeQueries({ predicate: (q) => q.queryKey[0] === "admin" });
      client.setQueryData(SESSION_KEY, null);
      router.push("/login");
    },
  });
}
