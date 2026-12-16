import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text } from 'react-native';

import { confirmPasswordReset } from '@/api/auth';
import { toApiError } from '@/api/errors';
import { useAuth } from '@/auth/AuthProvider';
import { Button } from '@/components/Button';
import { FormError } from '@/components/FormError';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';
import { useTheme } from '@/theme';

/** Dostępny także z deep linku `warhammerhub://reset-password?uid=…&token=…` (uid i token można też wpisać ręcznie). */
export default function ResetPasswordScreen() {
  const { colors, typography } = useTheme();
  const router = useRouter();
  const { status, logout } = useAuth();
  const params = useLocalSearchParams<{ uid?: string; token?: string }>();
  const [uid, setUid] = useState(params.uid ?? '');
  const [token, setToken] = useState(params.token ?? '');
  const [password, setPassword] = useState('');
  const [repeat, setRepeat] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<ReturnType<typeof toApiError>>(null);
  const [localErrors, setLocalErrors] = useState<Record<string, string>>({});

  const submit = async () => {
    const errors: Record<string, string> = {};
    if (!uid.trim()) errors.uid = 'Podaj identyfikator (uid) z linku.';
    if (!token.trim()) errors.token = 'Podaj token z linku.';
    if (!password) errors.new_password = 'Podaj nowe hasło.';
    else if (password !== repeat) errors.repeat = 'Hasła nie są takie same.';
    setLocalErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setError(null);
    setBusy(true);
    try {
      await confirmPasswordReset({ uid: uid.trim(), token: token.trim(), new_password: password });
      setDone(true);
    } catch (e) {
      setError(toApiError(e));
    } finally {
      setBusy(false);
    }
  };

  const goToLogin = async () => {
    // Reset hasła unieważnia wszystkie sesje – jeśli ktoś jest zalogowany, wylogowujemy lokalnie.
    if (status === 'authenticated') await logout();
    else router.replace('/login');
  };

  const fieldError = (field: string) => localErrors[field] ?? error?.fieldErrors[field];

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Nowe hasło' }} />
      {done ? (
        <>
          <Text style={[typography.body, { color: colors.success }]}>Hasło zostało zmienione. Możesz się zalogować.</Text>
          <Button title="Przejdź do logowania" onPress={goToLogin} />
        </>
      ) : (
        <>
          <Text style={[typography.body, { color: colors.textMuted }]}>
            Ustaw nowe hasło. Identyfikator i token są w linku z maila – po otwarciu linku w telefonie wypełnią się same.
          </Text>
          <TextField label="Identyfikator (uid)" value={uid} onChangeText={setUid} autoCapitalize="none" autoCorrect={false} error={fieldError('uid')} />
          <TextField label="Token" value={token} onChangeText={setToken} autoCapitalize="none" autoCorrect={false} error={fieldError('token')} />
          <TextField
            label="Nowe hasło"
            value={password}
            onChangeText={setPassword}
            secureTextEntry
            autoCapitalize="none"
            autoComplete="new-password"
            error={fieldError('new_password')}
          />
          <TextField
            label="Powtórz nowe hasło"
            value={repeat}
            onChangeText={setRepeat}
            secureTextEntry
            autoCapitalize="none"
            error={fieldError('repeat')}
          />
          <FormError message={error?.formMessage(['uid', 'token', 'new_password'])} />
          <Button title="Ustaw nowe hasło" onPress={submit} loading={busy} />
        </>
      )}
    </Screen>
  );
}
