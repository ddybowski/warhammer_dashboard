import { useQueryClient } from '@tanstack/react-query';
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';

import * as authApi from '@/api/auth';
import { setAuthFailureHandler } from '@/api/client';
import { ApiError } from '@/api/errors';
import { clearTokens, loadTokens, saveTokens } from '@/api/tokenStorage';
import type { AuthResponse, LoginPayload, RegisterPayload, User } from '@/api/types';
import { getMe } from '@/api/users';

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated' | 'offline';

type AuthContextValue = {
  status: AuthStatus;
  user: User | null;
  login: (payload: LoginPayload) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
  /** Aktualizuje dane zalogowanego użytkownika (po edycji profilu). */
  setUser: (user: User) => void;
  /** Ponowne pobranie profilu (np. po weryfikacji e-maila). */
  refreshUser: () => Promise<void>;
  /** Ponowna próba po błędzie połączenia przy starcie. */
  retry: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [user, setUserState] = useState<User | null>(null);
  const [attempt, setAttempt] = useState(0);
  const mounted = useRef(true);

  const resetLocalState = useCallback(() => {
    queryClient.clear();
    setUserState(null);
    setStatus('unauthenticated');
  }, [queryClient]);

  useEffect(() => {
    mounted.current = true;
    // Gdy sesji nie da się odświeżyć, klient API wyczyścił tokeny – wracamy do logowania.
    setAuthFailureHandler(() => {
      if (mounted.current) resetLocalState();
    });
    return () => {
      mounted.current = false;
      setAuthFailureHandler(null);
    };
  }, [resetLocalState]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setStatus('loading');
      const tokens = await loadTokens();
      if (!tokens) {
        if (!cancelled) setStatus('unauthenticated');
        return;
      }
      try {
        const me = await getMe();
        if (cancelled) return;
        setUserState(me);
        setStatus('authenticated');
      } catch (error) {
        if (cancelled) return;
        if (error instanceof ApiError && (error.kind === 'network' || error.kind === 'timeout' || error.status >= 500)) {
          setStatus('offline');
        } else {
          await clearTokens();
          resetLocalState();
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [attempt, resetLocalState]);

  const applyAuthResponse = useCallback(async (response: AuthResponse) => {
    await saveTokens({ access: response.access, refresh: response.refresh });
    setUserState(response.user);
    setStatus('authenticated');
  }, []);

  const login = useCallback(
    async (payload: LoginPayload) => {
      queryClient.clear();
      await applyAuthResponse(await authApi.login({ ...payload, email: payload.email.trim() }));
    },
    [applyAuthResponse, queryClient],
  );

  const register = useCallback(
    async (payload: RegisterPayload) => {
      queryClient.clear();
      await applyAuthResponse(await authApi.register(payload));
    },
    [applyAuthResponse, queryClient],
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      await clearTokens();
      resetLocalState();
    }
  }, [resetLocalState]);

  const logoutAll = useCallback(async () => {
    try {
      await authApi.logoutAll();
    } catch {
      // wylogowujemy lokalnie niezależnie od wyniku
    } finally {
      await clearTokens();
      resetLocalState();
    }
  }, [resetLocalState]);

  const refreshUser = useCallback(async () => {
    setUserState(await getMe());
  }, []);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  const value = useMemo<AuthContextValue>(
    () => ({ status, user, login, register, logout, logoutAll, setUser: setUserState, refreshUser, retry }),
    [status, user, login, register, logout, logoutAll, refreshUser, retry],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth musi być użyte wewnątrz AuthProvider');
  return context;
}
