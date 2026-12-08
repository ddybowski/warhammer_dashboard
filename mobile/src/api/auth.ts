import { post, request } from './client';
import { loadTokens } from './tokenStorage';
import type {
  AuthResponse,
  ChangePasswordPayload,
  EmailVerifyPayload,
  LoginPayload,
  PasswordResetConfirmPayload,
  RegisterPayload,
  Tokens,
} from './types';

export const login = (payload: LoginPayload) =>
  request<AuthResponse>('/auth/token/', { method: 'POST', json: payload, auth: false });

export const register = (payload: RegisterPayload) =>
  request<AuthResponse>('/auth/register/', { method: 'POST', json: payload, auth: false });

/** Wylogowanie z tego urządzenia: unieważnia refresh token. Błędy ignorujemy. */
export async function logout(): Promise<void> {
  const before = await loadTokens();
  if (!before) return;
  try {
    await post('/auth/logout/', { refresh: before.refresh });
  } catch {
    // Jeśli access wygasł, żądanie odświeżyło parę tokenów – unieważnij nowy refresh.
    const after = await loadTokens();
    if (after && after.refresh !== before.refresh) {
      try {
        await post('/auth/logout/', { refresh: after.refresh });
      } catch {
        // ignorujemy
      }
    }
  }
}

export const logoutAll = () => post('/auth/logout/all/');

export const changePassword = (payload: ChangePasswordPayload) =>
  post<Tokens>('/auth/password/change/', payload);

export const requestPasswordReset = (email: string) =>
  request('/auth/password/reset/', { method: 'POST', json: { email }, auth: false });

export const confirmPasswordReset = (payload: PasswordResetConfirmPayload) =>
  request('/auth/password/reset/confirm/', { method: 'POST', json: payload, auth: false });

export const verifyEmail = (payload: EmailVerifyPayload) =>
  request('/auth/email/verify/', { method: 'POST', json: payload, auth: false });

export const resendVerification = () => post('/auth/email/verify/resend/');

