import { useQuery } from "@tanstack/react-query";

import { getUnreadCount } from "../services/notifications";

export const unreadCountQueryKey = ["notifications", "unread-count"] as const;

export function useUnreadNotifications() {
  return useQuery({
    queryKey: unreadCountQueryKey,
    queryFn: ({ signal }) => getUnreadCount(signal),
    staleTime: 30_000,
    refetchInterval: 60_000,
    refetchOnWindowFocus: true,
  });
}
