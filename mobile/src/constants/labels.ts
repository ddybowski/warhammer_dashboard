import type { Category, ProjectStatus, Visibility } from '@/api/types';

export const PROJECT_STATUS_LABELS: Record<ProjectStatus, string> = {
  planned: 'planowany',
  in_progress: 'w trakcie',
  paused: 'wstrzymany',
  completed: 'ukończony',
};

export const PROJECT_STATUSES: ProjectStatus[] = ['planned', 'in_progress', 'paused', 'completed'];

export const VISIBILITY_LABELS: Record<Visibility, string> = {
  private: 'prywatny',
  public: 'publiczny',
};

export const VISIBILITIES: Visibility[] = ['private', 'public'];

export const TOOL_CATEGORY_LABELS: Record<Category, string> = {
  brush: 'pędzel',
  airbrush: 'aerograf',
  sponge: 'gąbka',
  palette: 'paleta',
  modeling: 'narzędzie modelarskie',
  other: 'inne',
};

export const TOOL_CATEGORIES: Category[] = ['brush', 'airbrush', 'sponge', 'palette', 'modeling', 'other'];
