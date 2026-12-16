import { useInfiniteQuery, type QueryKey } from '@tanstack/react-query';

import type { Paged } from '@/api/types';

export type ListResult<T> = {
  items: T[];
  isLoading: boolean;
  isRefetching: boolean;
  error: Error | null;
  refetch: () => void;
  fetchNextPage: () => void;
  hasNextPage: boolean;
  isFetchingNextPage: boolean;
};

/** Nieskończona lista nad paginowanym API DRF (`results` + `next`). */
export function useInfiniteList<T>(
  queryKey: QueryKey,
  fetchPage: (page: number) => Promise<Paged<T>>,
  enabled = true,
): ListResult<T> {
  const query = useInfiniteQuery({
    queryKey,
    enabled,
    initialPageParam: 1,
    queryFn: ({ pageParam }) => fetchPage(pageParam),
    getNextPageParam: (last, pages) => (last.next ? pages.length + 1 : undefined),
  });

  return {
    items: query.data?.pages.flatMap((page) => page.results) ?? [],
    isLoading: query.isLoading,
    isRefetching: query.isRefetching && !query.isFetchingNextPage,
    error: query.error,
    refetch: () => void query.refetch(),
    fetchNextPage: () => {
      if (query.hasNextPage && !query.isFetchingNextPage) void query.fetchNextPage();
    },
    hasNextPage: query.hasNextPage,
    isFetchingNextPage: query.isFetchingNextPage,
  };
}
