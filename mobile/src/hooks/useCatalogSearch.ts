import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { createTool, listTechniques, searchMiniatures, searchPaints, searchTools } from '@/api/catalog';
import type { Category } from '@/api/types';

import { keys } from './queryKeys';
import { useInfiniteList } from './useInfiniteList';

export const useMiniatureSearch = (term: string, enabled = true) =>
  useInfiniteList(keys.search('miniatures', term), (page) => searchMiniatures(term, page), enabled);

export const usePaintSearch = (term: string, enabled = true) =>
  useInfiniteList(keys.search('paints', term), (page) => searchPaints(term, page), enabled);

export const useToolSearch = (term: string, enabled = true) =>
  useInfiniteList(keys.search('tools', term), (page) => searchTools(term, page), enabled);

export function useTechniques() {
  return useQuery({ queryKey: keys.techniques, queryFn: listTechniques, staleTime: 5 * 60 * 1000 });
}

export function useCreateTool() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { name: string; category: Category }) => createTool(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['catalog', 'tools'] }),
  });
}
