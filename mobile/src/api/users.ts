import { appendFile, get, patch, postForm } from './client';
import type { PickedImage, ProfilePatch, User } from './types';

export const getMe = () => get<User>('/users/me/');

export const updateMe = (payload: ProfilePatch) => patch<User>('/users/me/', payload);

export function updateAvatar(image: PickedImage) {
  const form = new FormData();
  appendFile(form, 'avatar', image);
  return postForm<User>('/users/me/', form, 'PATCH');
}
