import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { createStage, deleteStage, getStage, reorderStages, updateStage } from '@/api/projects';
import type { ProjectDetail, StageWritePayload } from '@/api/types';

import { keys } from './queryKeys';

export function useStage(id: number) {
  return useQuery({ queryKey: keys.stage(id), queryFn: () => getStage(id), enabled: Number.isFinite(id) });
}

export function useStageMutations(projectId?: number) {
  const queryClient = useQueryClient();
  const invalidate = () => queryClient.invalidateQueries({ queryKey: keys.projects });

  const create = useMutation({
    mutationFn: (payload: { name: string; description?: string }) => createStage(projectId as number, payload),
    onSuccess: invalidate,
  });

  const update = useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: StageWritePayload }) => updateStage(id, payload),
    onSuccess: invalidate,
  });

  const remove = useMutation({ mutationFn: (id: number) => deleteStage(id), onSuccess: invalidate });

  /** Zmiana kolejności z natychmiastowym podglądem; przy błędzie przywracamy poprzedni stan. */
  const reorder = useMutation({
    mutationFn: (ids: number[]) => reorderStages(projectId as number, ids),
    onMutate: async (ids) => {
      const key = keys.project(projectId as number);
      await queryClient.cancelQueries({ queryKey: key });
      const previous = queryClient.getQueryData<ProjectDetail>(key);
      if (previous) {
        const byId = new Map(previous.stages.map((stage) => [stage.id, stage]));
        const stages = ids.map((id) => byId.get(id)).filter((s): s is NonNullable<typeof s> => Boolean(s));
        queryClient.setQueryData<ProjectDetail>(key, { ...previous, stages });
      }
      return { previous };
    },
    onError: (_error, _ids, context) => {
      if (context?.previous) queryClient.setQueryData(keys.project(projectId as number), context.previous);
    },
    onSettled: invalidate,
  });

  return { create, update, remove, reorder };
}
