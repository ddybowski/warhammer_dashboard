import { useMutation } from '@tanstack/react-query';

import { changePassword, resendVerification } from '@/api/auth';
import { saveTokens } from '@/api/tokenStorage';
import type { ChangePasswordPayload, PickedImage, ProfilePatch } from '@/api/types';
import { updateAvatar, updateMe } from '@/api/users';
import { useAuth } from '@/auth/AuthProvider';

export function useProfile() {
  const { user, setUser, refreshUser } = useAuth();

  const update = useMutation({
    mutationFn: (payload: ProfilePatch) => updateMe(payload),
    onSuccess: setUser,
  });

  const changeAvatar = useMutation({
    mutationFn: (image: PickedImage) => updateAvatar(image),
    onSuccess: setUser,
  });

  const resend = useMutation({ mutationFn: resendVerification });

  return { user, update, changeAvatar, resend, refreshUser };
}

export function useChangePassword() {
  return useMutation({
    mutationFn: async (payload: ChangePasswordPayload) => {
      const tokens = await changePassword(payload);
      // Inne urządzenia zostały wylogowane – zapisujemy nową parę tokenów dla tego.
      await saveTokens(tokens);
    },
  });
}
