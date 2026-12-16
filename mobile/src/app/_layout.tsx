import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';

import { ApiError } from '@/api/errors';
import { AuthProvider, useAuth } from '@/auth/AuthProvider';
import { ErrorView } from '@/components/ErrorView';
import { Screen } from '@/components/Screen';
import { useTheme } from '@/theme';

SplashScreen.preventAutoHideAsync();

function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 15 * 1000,
        // Błędów 4xx nie ponawiamy – to nie przejściowa awaria.
        retry: (count, error) => !(error instanceof ApiError && error.status >= 400 && error.status < 500) && count < 1,
      },
    },
  });
}

function RootNavigator() {
  const { status, retry } = useAuth();
  const { colors, scheme } = useTheme();

  useEffect(() => {
    if (status !== 'loading') void SplashScreen.hideAsync();
  }, [status]);

  const navigationTheme = {
    ...(scheme === 'dark' ? DarkTheme : DefaultTheme),
    colors: {
      ...(scheme === 'dark' ? DarkTheme : DefaultTheme).colors,
      primary: colors.accent,
      background: colors.background,
      card: colors.surface,
      text: colors.text,
      border: colors.border,
    },
  };

  if (status === 'loading') return null;

  if (status === 'offline') {
    return (
      <Screen>
        <ErrorView
          error={new ApiError('Nie można połączyć się z serwerem. Sprawdź Wi-Fi i adres API (EXPO_PUBLIC_API_URL).')}
          onRetry={retry}
        />
      </Screen>
    );
  }

  const isAuthenticated = status === 'authenticated';

  return (
    <ThemeProvider value={navigationTheme}>
      <StatusBar style="auto" />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: colors.surface },
          headerTintColor: colors.text,
          headerBackTitle: 'Wstecz',
          contentStyle: { backgroundColor: colors.background },
        }}
      >
        <Stack.Protected guard={isAuthenticated}>
          <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
          <Stack.Screen name="projects/new" options={{ title: 'Nowy projekt' }} />
          <Stack.Screen name="projects/[id]/index" options={{ title: 'Projekt' }} />
          <Stack.Screen name="projects/[id]/edit" options={{ title: 'Edytuj projekt' }} />
          <Stack.Screen name="projects/[id]/new-stage" options={{ title: 'Nowy etap' }} />
          <Stack.Screen name="stages/[id]/index" options={{ title: 'Edytuj etap' }} />
          <Stack.Screen name="stages/[id]/new-step" options={{ title: 'Nowy krok' }} />
          <Stack.Screen name="steps/[id]" options={{ title: 'Edytuj krok' }} />
          <Stack.Screen name="profile-edit" options={{ title: 'Edytuj profil' }} />
          <Stack.Screen name="change-password" options={{ title: 'Zmień hasło' }} />
        </Stack.Protected>
        <Stack.Protected guard={!isAuthenticated}>
          <Stack.Screen name="(auth)" options={{ headerShown: false }} />
        </Stack.Protected>
      </Stack>
    </ThemeProvider>
  );
}

export default function RootLayout() {
  const [queryClient] = useState(createQueryClient);
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <RootNavigator />
      </AuthProvider>
    </QueryClientProvider>
  );
}
