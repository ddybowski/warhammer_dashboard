import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Text } from 'react-native';

import { requestPasswordReset } from '@/api/auth';
import { toApiError } from '@/api/errors';
import { Button } from '@/components/Button';
import { FormError } from '@/components/FormError';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';
import { useTheme } from '@/theme';

export default function ForgotPasswordScreen() {
  const { colors, typography } = useTheme();
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<ReturnType<typeof toApiError>>(null);

  const submit = async () => {
    if (!email.trim()) {
      setError(toApiError(new Error('Podaj adres e-mail.')));
      return;
    }
    setError(null);
    setBusy(true);
    try {
      await requestPasswordReset(email.trim());
      setSent(true);
    } catch (e) {
      setError(toApiError(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen scroll>
      <Text style={[typography.body, { color: colors.textMuted }]}>
        Podaj e-mail konta. Jeśli istnieje, wyślemy wiadomość z linkiem do ustawienia nowego hasła.
      </Text>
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
      <FormError message={error?.formMessage(['email'])} />
      {sent ? (
        <Text style={[typography.body, { color: colors.success }]}>
          Jeśli konto o tym adresie istnieje, wysłaliśmy na nie wiadomość z linkiem do resetu hasła.
        </Text>
      ) : null}
      <Button title="Wyślij link" onPress={submit} loading={busy} />
      <Button title="Mam już link lub kod z maila" variant="ghost" onPress={() => router.push('/reset-password')} />
    </Screen>
  );
}
