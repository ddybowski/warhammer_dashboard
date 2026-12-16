import { Platform } from 'react-native';

import { ApiError, networkError, parseApiError, timeoutError } from './errors';
import { clearTokens, loadTokens, saveTokens } from './tokenStorage';
import type { Tokens } from './types';

const DEFAULT_URL = Platform.OS === 'android' ? 'http://10.0.2.2:8001' : 'http://localhost:8001';

/** Adres API z `EXPO_PUBLIC_API_URL` (IP komputera w sieci lokalnej), bez końcowego ukośnika. */
export const API_URL = (process.env.EXPO_PUBLIC_API_URL || DEFAULT_URL).replace(/\/+$/, '');

type Query = Record<string, string | number | boolean | null | undefined>;

export type RequestOptions = {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
  /** Ciało JSON. */
  json?: unknown;
  /** Ciało multipart (zdjęcia). */
  form?: FormData;
  query?: Query;
  /** Czy dołączać token i obsługiwać 401 (domyślnie tak). */
  auth?: boolean;
  timeoutMs?: number;
};

let onAuthFailure: (() => void) | null = null;

/** AuthProvider rejestruje tu funkcję wywoływaną, gdy sesji nie da się odświeżyć. */
export function setAuthFailureHandler(handler: (() => void) | null) {
  onAuthFailure = handler;
}

function buildUrl(path: string, query?: Query): string {
  const base = path.startsWith('http') ? path : `${API_URL}/api${path}`;
  if (!query) return base;
  const parts = Object.entries(query)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`);
  return parts.length ? `${base}${base.includes('?') ? '&' : '?'}${parts.join('&')}` : base;
}

async function send(path: string, options: RequestOptions, accessToken?: string): Promise<Response> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;

  let body: BodyInit | undefined;
  if (options.form) {
    body = options.form; // Content-Type z boundary ustawia fetch
  } else if (options.json !== undefined) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(options.json);
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), options.timeoutMs ?? (options.form ? 60000 : 20000));
  try {
    return await fetch(buildUrl(path, options.query), {
      method: options.method ?? 'GET',
      headers,
      body,
      signal: controller.signal,
    });
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') throw timeoutError();
    throw networkError();
  } finally {
    clearTimeout(timeout);
  }
}

async function parse<T>(response: Response): Promise<T> {
  if (response.status === 204) return undefined as T;
  const text = await response.text();
  let data: unknown = undefined;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = undefined;
    }
  }
  if (!response.ok) throw parseApiError(response.status, data);
  return data as T;
}

// --- Odświeżanie tokenów (jedno wspólne zapytanie dla równoległych 401) ---

let refreshPromise: Promise<string> | null = null;

async function localLogout() {
  await clearTokens();
  onAuthFailure?.();
}

async function doRefresh(): Promise<string> {
  const tokens = await loadTokens();
  if (!tokens) throw new ApiError('Sesja wygasła. Zaloguj się ponownie.', { status: 401 });

  // Błąd sieci przechodzi wyżej bez wylogowania – sesja może być nadal ważna.
  const response = await send('/auth/token/refresh/', { method: 'POST', json: { refresh: tokens.refresh } });
  if (!response.ok) {
    await localLogout();
    throw new ApiError('Sesja wygasła. Zaloguj się ponownie.', { status: 401 });
  }
  const data = (await response.json()) as Partial<Tokens>;
  if (!data.access) {
    await localLogout();
    throw new ApiError('Sesja wygasła. Zaloguj się ponownie.', { status: 401 });
  }
  // Refresh token jest rotowany – stary trafia na czarną listę, zapisujemy nową parę.
  await saveTokens({ access: data.access, refresh: data.refresh ?? tokens.refresh });
  return data.access;
}

function refreshAccessToken(): Promise<string> {
  if (!refreshPromise) {
    refreshPromise = doRefresh().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

export async function request<T = void>(path: string, options: RequestOptions = {}): Promise<T> {
  const auth = options.auth ?? true;
  if (!auth) return parse<T>(await send(path, options));

  const tokens = await loadTokens();
  if (!tokens) throw new ApiError('Sesja wygasła. Zaloguj się ponownie.', { status: 401 });

  let response = await send(path, options, tokens.access);
  if (response.status === 401) {
    const current = await loadTokens();
    // Ktoś inny zdążył już odświeżyć token – wystarczy powtórzyć zapytanie.
    const access = current && current.access !== tokens.access ? current.access : await refreshAccessToken();
    response = await send(path, options, access);
    if (response.status === 401) {
      await localLogout();
      throw new ApiError('Sesja wygasła. Zaloguj się ponownie.', { status: 401 });
    }
  }
  return parse<T>(response);
}

export const get = <T>(path: string, query?: Query) => request<T>(path, { query });
export const post = <T = void>(path: string, json?: unknown) => request<T>(path, { method: 'POST', json });
export const patch = <T>(path: string, json: unknown) => request<T>(path, { method: 'PATCH', json });
export const del = (path: string) => request(path, { method: 'DELETE' });

export function postForm<T>(path: string, form: FormData, method: 'POST' | 'PATCH' = 'POST') {
  return request<T>(path, { method, form });
}

/** Dołącza plik do FormData w formacie oczekiwanym przez React Native. */
export function appendFile(form: FormData, field: string, file: { uri: string; name: string; type: string }) {
  form.append(field, { uri: file.uri, name: file.name, type: file.type } as unknown as Blob);
}
