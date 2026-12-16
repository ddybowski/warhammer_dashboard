import { get, post } from './client';
import type { Category, Miniature, Paged, Paint, Technique, Tool } from './types';

export const searchMiniatures = (search: string, page = 1) =>
  get<Paged<Miniature>>('/catalog/miniatures/', { search, page });

export const searchPaints = (search: string, page = 1) =>
  get<Paged<Paint>>('/catalog/paints/', { search, page });

export const searchTools = (search: string, page = 1) =>
  get<Paged<Tool>>('/catalog/tools/', { search, page });

export const listTechniques = () => get<Technique[]>('/catalog/techniques/');

export const createTool = (payload: { name: string; category: Category }) =>
  post<Tool>('/catalog/tools/', payload);
