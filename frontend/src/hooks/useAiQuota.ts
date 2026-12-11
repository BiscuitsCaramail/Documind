import { useQuery } from "@tanstack/react-query";

import { fetchAiQuota } from "../services/api";

export const aiQuotaQueryKey = ["health", "ai-quota"] as const;

export function useAiQuota() {
  return useQuery({
    queryKey: aiQuotaQueryKey,
    queryFn: fetchAiQuota,
    retry: 1,
    staleTime: 15_000,
    refetchInterval: 30_000,
    refetchOnWindowFocus: true,
  });
}
