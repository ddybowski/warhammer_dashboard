import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text } from 'react-native';

import { verifyEmail } from '@/api/auth';
import { errorMessage } from '@/api/errors';
import { useAuth } from '@/auth/AuthProvider';
import { Button } from '@/components/Button';
import { LoadingView } from '@/components/LoadingView';
import { Screen } from '@/components/Screen';
import { useTheme } from '@/theme';

/** Deep link `warhammerhub://verify-email?uid=…&token=…` – potwierdza adres e-mail. */
export default function VerifyEmailScreen() {
  const { colors, typography } = useTheme();
  const router = useRouter();
  const { status, refreshUser } = useAuth();
  const { uid, token } = useLocalSearchParams<{ uid?: string; token?: string }>();
  const incomplete = !uid || !token;
  const [state, setState] = useState<'working' | 'ok' | 'error'>(incomplete ? 'error' : 'working');
  const [message, setMessage] = useState(incomplete ? 'Link jest niepełny – brakuje identyfikatora lub tokenu.' : '');

  useEffect(() => {
    let cancelled = false;
    if (!uid || !token) return;
    verifyEmail({ uid, token })
      .then(async () => {
        if (status === 'authenticated') await refreshUser().catch(() => undefined);
        if (!cancelled) setState('ok');
      })
      .catch((e) => {
        if (cancelled) return;
        setState('error');
        setMessage(errorMessage(e));
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [uid, token]);

  if (state === 'working') return <LoadingView />;

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Weryfikacja e-maila' }} />
      <Text style={[typography.heading, { color: state === 'ok' ? colors.success : colors.danger }]}>
        {state === 'ok' ? 'Adres e-mail został potwierdzony.' : 'Nie udało się potwierdzić adresu e-mail.'}
      </Text>
      {state === 'error' ? <Text style={[typography.body, { color: colors.textMuted }]}>{message}</Text> : null}
      <Button title="Dalej" onPress={() => router.replace('/')} />
    </Screen>
  );
}
