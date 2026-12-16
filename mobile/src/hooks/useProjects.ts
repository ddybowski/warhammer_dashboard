import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import {
  copyProject,
  createProject,
  deleteProject,
  deleteProjectPhoto,
  getProject,
  listProjects,
  setProjectPhotoCover,
  updateProject,
  uploadProjectPhoto,
} from '@/api/projects';
import type { PickedImage, ProjectStatus, ProjectWritePayload } from '@/api/types';

import { keys } from './queryKeys';
import { useInfiniteList } from './useInfiniteList';

export function useProjects(status?: ProjectStatus) {
  return useInfiniteList(keys.projectList(status), (page) => listProjects({ status, page }));
}

export function useProject(id: number) {
  return useQuery({ queryKey: keys.project(id), queryFn: () => getProject(id), enabled: Number.isFinite(id) });
}

function useInvalidateProjects() {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: keys.projects });
}

export function useCreateProject() {
  const invalidate = useInvalidateProjects();
  return useMutation({
    mutationFn: (payload: ProjectWritePayload) => createProject(payload),
    onSuccess: invalidate,
  });
}

export function useUpdateProject(id: number) {
  const invalidate = useInvalidateProjects();
  return useMutation({
    mutationFn: (payload: ProjectWritePayload) => updateProject(id, payload),
    onSuccess: invalidate,
  });
}

export function useDeleteProject() {
  const invalidate = useInvalidateProjects();
  return useMutation({ mutationFn: (id: number) => deleteProject(id), onSuccess: invalidate });
}

export function useCopyProject() {
  const invalidate = useInvalidateProjects();
  return useMutation({ mutationFn: (id: number) => copyProject(id), onSuccess: invalidate });
}

export function useProjectPhotos(projectId: number) {
  const invalidate = useInvalidateProjects();
  const upload = useMutation({
    mutationFn: (image: PickedImage) => uploadProjectPhoto(projectId, image),
    onSuccess: invalidate,
  });
  const setCover = useMutation({ mutationFn: (photoId: number) => setProjectPhotoCover(photoId), onSuccess: invalidate });
  const remove = useMutation({ mutationFn: (photoId: number) => deleteProjectPhoto(photoId), onSuccess: invalidate });
  return { upload, setCover, remove };
}
