import { useState } from 'react';

import { toApiError } from '@/api/errors';
import { useAuth } from '@/auth/AuthProvider';
import { Button } from '@/components/Button';
import { FormError } from '@/components/FormError';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';

const FIELDS = ['email', 'username', 'password', 'display_name'];

export default function RegisterScreen() {
  const { register } = useAuth();
  const [email, setEmail] = useState('');
  const [username, setUsername] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ReturnType<typeof toApiError>>(null);
  const [localErrors, setLocalErrors] = useState<Record<string, string>>({});

  const submit = async () => {
    const errors: Record<string, string> = {};
    if (!email.trim()) errors.email = 'Podaj adres e-mail.';
    if (!username.trim()) errors.username = 'Podaj nick.';
    if (!password) errors.password = 'Podaj hasło.';
    setLocalErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setError(null);
    setBusy(true);
    try {
      await register({
        email: email.trim(),
        username: username.trim(),
        password,
        ...(displayName.trim() ? { display_name: displayName.trim() } : {}),
      });
    } catch (e) {
      setError(toApiError(e));
      setBusy(false);
    }
  };

  const fieldError = (field: string) => localErrors[field] ?? error?.fieldErrors[field];

  return (
    <Screen scroll>
      <TextField
        label="E-mail"
        value={email}
        onChangeText={setEmail}
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
        autoCorrect={false}
        error={fieldError('email')}
      />
      <TextField
        label="Nick"
        hint="Publiczna nazwa w społeczności."
        value={username}
        onChangeText={setUsername}
        autoCapitalize="none"
        autoCorrect={false}
        error={fieldError('username')}
      />
      <TextField
        label="Wyświetlana nazwa (opcjonalnie)"
        value={displayName}
        onChangeText={setDisplayName}
        error={fieldError('display_name')}
      />
      <TextField
        label="Hasło"
        hint="Min. 8 znaków, nie same cyfry."
        value={password}
        onChangeText={setPassword}
        secureTextEntry
        autoCapitalize="none"
        autoComplete="new-password"
        error={fieldError('password')}
      />
      <FormError message={error?.formMessage(FIELDS)} />
      <Button title="Załóż konto" onPress={submit} loading={busy} />
    </Screen>
  );
}
