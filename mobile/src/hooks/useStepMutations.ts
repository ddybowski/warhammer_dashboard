import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import {
  createStep,
  deleteStep,
  deleteStepPhoto,
  getStep,
  reorderSteps,
  updateStep,
  uploadStepPhoto,
} from '@/api/projects';
import type { PickedImage, ProjectDetail, StepWritePayload } from '@/api/types';

import { keys } from './queryKeys';

export function useStep(id: number) {
  return useQuery({ queryKey: keys.step(id), queryFn: () => getStep(id), enabled: Number.isFinite(id) });
}

export function useCreateStep(stageId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: StepWritePayload) => createStep(stageId, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: keys.projects }),
  });
}

export function useStepMutations(stepId: number) {
  const queryClient = useQueryClient();
  const invalidate = () => queryClient.invalidateQueries({ queryKey: keys.projects });

  const update = useMutation({ mutationFn: (payload: StepWritePayload) => updateStep(stepId, payload), onSuccess: invalidate });
  const remove = useMutation({ mutationFn: () => deleteStep(stepId), onSuccess: invalidate });
  const uploadPhoto = useMutation({
    mutationFn: (image: PickedImage) => uploadStepPhoto(stepId, image),
    onSuccess: invalidate,
  });
  const removePhoto = useMutation({ mutationFn: (photoId: number) => deleteStepPhoto(photoId), onSuccess: invalidate });
  return { update, remove, uploadPhoto, removePhoto };
}

/** Akcje na krokach z ekranu projektu: zaznaczanie „zrobione” (optymistyczne) i zmiana kolejności. */
export function useProjectStepActions(projectId: number) {
  const queryClient = useQueryClient();
  const key = keys.project(projectId);
  const invalidate = () => queryClient.invalidateQueries({ queryKey: keys.projects });

  async function optimistic(change: (project: ProjectDetail) => ProjectDetail) {
    await queryClient.cancelQueries({ queryKey: key });
    const previous = queryClient.getQueryData<ProjectDetail>(key);
    if (previous) queryClient.setQueryData<ProjectDetail>(key, change(previous));
    return { previous };
  }
  const rollback = (context?: { previous?: ProjectDetail }) => {
    if (context?.previous) queryClient.setQueryData(key, context.previous);
  };

  const toggleDone = useMutation({
    mutationFn: ({ stepId, isDone }: { stepId: number; isDone: boolean }) => updateStep(stepId, { is_done: isDone }),
    onMutate: ({ stepId, isDone }) =>
      optimistic((project) => {
        const stages = project.stages.map((stage) => ({
          ...stage,
          steps: stage.steps.map((step) => (step.id === stepId ? { ...step, is_done: isDone } : step)),
        }));
        const all = stages.flatMap((stage) => stage.steps);
        return { ...project, stages, progress: { done: all.filter((s) => s.is_done).length, total: all.length } };
      }),
    onError: (_e, _v, context) => rollback(context),
    onSettled: invalidate,
  });

  const reorder = useMutation({
    mutationFn: ({ stageId, ids }: { stageId: number; ids: number[] }) => reorderSteps(stageId, ids),
    onMutate: ({ stageId, ids }) =>
      optimistic((project) => ({
        ...project,
        stages: project.stages.map((stage) => {
          if (stage.id !== stageId) return stage;
          const byId = new Map(stage.steps.map((step) => [step.id, step]));
          return { ...stage, steps: ids.map((id) => byId.get(id)).filter((s): s is NonNullable<typeof s> => Boolean(s)) };
        }),
      })),
    onError: (_e, _v, context) => rollback(context),
    onSettled: invalidate,
  });

  return { toggleDone, reorder };
}
