import * as SecureStoreNative from 'expo-secure-store';
import { Platform } from 'react-native';

// expo-secure-store nie działa w przeglądarce – w wersji web (tylko podgląd deweloperski) używamy localStorage.
const SecureStore =
  Platform.OS === 'web'
    ? {
        getItemAsync: async (key: string) => globalThis.localStorage?.getItem(key) ?? null,
        setItemAsync: async (key: string, value: string) => globalThis.localStorage?.setItem(key, value),
        deleteItemAsync: async (key: string) => globalThis.localStorage?.removeItem(key),
      }
    : SecureStoreNative;

import type { Tokens } from './types';

const ACCESS_KEY = 'whph.access';
const REFRESH_KEY = 'whph.refresh';

let cache: Tokens | null = null;
let loaded = false;

export async function loadTokens(): Promise<Tokens | null> {
  if (loaded) return cache;
  const [access, refresh] = await Promise.all([
    SecureStore.getItemAsync(ACCESS_KEY),
    SecureStore.getItemAsync(REFRESH_KEY),
  ]);
  cache = access && refresh ? { access, refresh } : null;
  loaded = true;
  return cache;
}

export async function saveTokens(tokens: Tokens): Promise<void> {
  cache = { access: tokens.access, refresh: tokens.refresh };
  loaded = true;
  await Promise.all([
    SecureStore.setItemAsync(ACCESS_KEY, tokens.access),
    SecureStore.setItemAsync(REFRESH_KEY, tokens.refresh),
  ]);
}

export async function clearTokens(): Promise<void> {
  cache = null;
  loaded = true;
  await Promise.all([SecureStore.deleteItemAsync(ACCESS_KEY), SecureStore.deleteItemAsync(REFRESH_KEY)]);
}
