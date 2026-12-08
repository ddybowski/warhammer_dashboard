import { Link } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';

import { toApiError } from '@/api/errors';
import { useAuth } from '@/auth/AuthProvider';
import { Button } from '@/components/Button';
import { FormError } from '@/components/FormError';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';
import { useTheme } from '@/theme';

const DEV_EMAIL = 'tester@example.com';
const DEV_PASSWORD = 'Malowanie123!';

export default function LoginScreen() {
  const { colors, spacing, typography } = useTheme();
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ReturnType<typeof toApiError>>(null);
  const [localError, setLocalError] = useState('');

  const submit = async () => {
    if (!email.trim() || !password) {
      setLocalError('Podaj e-mail i hasło.');
      return;
    }
    setLocalError('');
    setError(null);
    setBusy(true);
    try {
      await login({ email: email.trim(), password });
    } catch (e) {
      setError(toApiError(e));
      setBusy(false);
    }
  };

  return (
    <Screen scroll edges={['top', 'bottom']}>
      <View style={{ gap: spacing.sm, paddingTop: spacing.xxl }}>
        <Text style={[typography.title, { color: colors.accent }]}>Warhammer Painting Hub</Text>
        <Text style={[typography.body, { color: colors.textMuted }]}>Zaloguj się, aby zarządzać swoimi projektami malowania.</Text>
      </View>

      <TextField
        label="E-mail"
        value={email}
        onChangeText={setEmail}
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
        autoCorrect={false}
        error={error?.fieldErrors.email}
      />
      <TextField
        label="Hasło"
        value={password}
        onChangeText={setPassword}
        secureTextEntry
        autoCapitalize="none"
        autoComplete="current-password"
        error={error?.fieldErrors.password}
      />
      <FormError message={localError || error?.formMessage(['email', 'password'])} />
      <Button title="Zaloguj się" onPress={submit} loading={busy} />

      <View style={{ gap: spacing.sm, alignItems: 'center' }}>
        <Link href="/forgot-password" style={[typography.body, { color: colors.accent }]}>
          Nie pamiętam hasła
        </Link>
        <Link href="/register" style={[typography.body, { color: colors.accent }]}>
          Załóż konto
        </Link>
      </View>

      {__DEV__ ? (
        <View style={{ gap: spacing.xs, alignItems: 'center' }}>
          <Text style={[typography.caption, { color: colors.textMuted, textAlign: 'center' }]}>
            Konto testowe: {DEV_EMAIL} / {DEV_PASSWORD}
          </Text>
          <Button
            title="Wypełnij dane testowe"
            variant="ghost"
            small
            onPress={() => {
              setEmail(DEV_EMAIL);
              setPassword(DEV_PASSWORD);
            }}
          />
        </View>
      ) : null}
    </Screen>
  );
}
