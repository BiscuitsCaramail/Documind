import { useQuery } from "@tanstack/react-query";

import { fetchReadiness } from "../services/api";

export const healthQueryKey = ["health", "ready"] as const;

export function useHealth() {
  return useQuery({
    queryKey: healthQueryKey,
    queryFn: fetchReadiness,
    retry: 1,
    staleTime: 5_000,
    refetchInterval: 15_000,
    refetchOnWindowFocus: true,
  });
}
