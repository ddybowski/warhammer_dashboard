import type { ProjectStatus } from '@/api/types';

// Wszystko, co dotyczy projektów (lista, szczegóły, etapy, kroki), siedzi pod jednym korzeniem,
// dzięki czemu jedno `invalidateQueries({ queryKey: keys.projects })` odświeża widoki po każdej mutacji.
export const keys = {
  projects: ['projects'] as const,
  projectList: (status?: ProjectStatus) => ['projects', 'list', status ?? 'all'] as const,
  project: (id: number) => ['projects', 'detail', id] as const,
  stage: (id: number) => ['projects', 'stage', id] as const,
  step: (id: number) => ['projects', 'step', id] as const,
  techniques: ['catalog', 'techniques'] as const,
  search: (kind: 'miniatures' | 'paints' | 'tools', term: string) => ['catalog', kind, term] as const,
};
