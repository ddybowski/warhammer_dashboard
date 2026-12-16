import { appendFile, del, get, patch, post, postForm } from './client';
import type {
  Paged,
  PickedImage,
  ProjectDetail,
  ProjectListItem,
  ProjectPhoto,
  ProjectStatus,
  ProjectWritePayload,
  Stage,
  StageWritePayload,
  Step,
  StepPhoto,
  StepWritePayload,
} from './types';

// --- Projekty ---

export const listProjects = (params: { status?: ProjectStatus; page?: number }) =>
  get<Paged<ProjectListItem>>('/projects/', { status: params.status, page: params.page });

export const getProject = (id: number) => get<ProjectDetail>(`/projects/${id}/`);

export const createProject = (payload: ProjectWritePayload) => post<ProjectDetail>('/projects/', payload);

export const updateProject = (id: number, payload: ProjectWritePayload) =>
  patch<ProjectDetail>(`/projects/${id}/`, payload);

export const deleteProject = (id: number) => del(`/projects/${id}/`);

export const copyProject = (id: number, name?: string) =>
  post<ProjectDetail>(`/projects/${id}/copy/`, name ? { name } : {});

// --- Zdjęcia projektu ---

export function uploadProjectPhoto(projectId: number, image: PickedImage) {
  const form = new FormData();
  appendFile(form, 'image', image);
  return postForm<ProjectPhoto>(`/projects/${projectId}/photos/`, form);
}

export const setProjectPhotoCover = (photoId: number) =>
  patch<ProjectPhoto>(`/project-photos/${photoId}/`, { is_cover: true });

export const deleteProjectPhoto = (photoId: number) => del(`/project-photos/${photoId}/`);

// --- Etapy ---

export const getStage = (id: number) => get<Stage>(`/stages/${id}/`);

export const createStage = (projectId: number, payload: { name: string; description?: string }) =>
  post<Stage>(`/projects/${projectId}/stages/`, payload);

export const updateStage = (id: number, payload: StageWritePayload) => patch<Stage>(`/stages/${id}/`, payload);

export const deleteStage = (id: number) => del(`/stages/${id}/`);

export const reorderStages = (projectId: number, ids: number[]) =>
  post(`/projects/${projectId}/stages/reorder/`, { ids });

// --- Kroki ---

export const getStep = (id: number) => get<Step>(`/steps/${id}/`);

export const createStep = (stageId: number, payload: StepWritePayload) =>
  post<Step>(`/stages/${stageId}/steps/`, payload);

export const updateStep = (id: number, payload: StepWritePayload) => patch<Step>(`/steps/${id}/`, payload);

export const deleteStep = (id: number) => del(`/steps/${id}/`);

export const reorderSteps = (stageId: number, ids: number[]) =>
  post(`/stages/${stageId}/steps/reorder/`, { ids });

export function uploadStepPhoto(stepId: number, image: PickedImage) {
  const form = new FormData();
  appendFile(form, 'image', image);
  return postForm<StepPhoto>(`/steps/${stepId}/photos/`, form);
}

export const deleteStepPhoto = (photoId: number) => del(`/step-photos/${photoId}/`);
