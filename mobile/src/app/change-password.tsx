import { Stack, useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert } from 'react-native';

import { toApiError } from '@/api/errors';
import { Button } from '@/components/Button';
import { FormError } from '@/components/FormError';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';
import { useChangePassword } from '@/hooks/useProfile';

export default function ChangePasswordScreen() {
  const router = useRouter();
  const change = useChangePassword();
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [repeat, setRepeat] = useState('');
  const [localErrors, setLocalErrors] = useState<Record<string, string>>({});
  const error = toApiError(change.error);

  const submit = () => {
    const errors: Record<string, string> = {};
    if (!oldPassword) errors.old_password = 'Podaj obecne hasło.';
    if (!newPassword) errors.new_password = 'Podaj nowe hasło.';
    else if (newPassword !== repeat) errors.repeat = 'Hasła nie są takie same.';
    setLocalErrors(errors);
    if (Object.keys(errors).length > 0) return;

    change.mutate(
      { old_password: oldPassword, new_password: newPassword },
      {
        onSuccess: () => {
          Alert.alert('Hasło zmienione', 'Inne urządzenia zostały wylogowane.');
          router.back();
        },
      },
    );
  };

  const fieldError = (field: string) => localErrors[field] ?? error?.fieldErrors[field];

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Zmień hasło' }} />
      <TextField label="Obecne hasło" value={oldPassword} onChangeText={setOldPassword} secureTextEntry autoCapitalize="none" error={fieldError('old_password')} />
      <TextField label="Nowe hasło" value={newPassword} onChangeText={setNewPassword} secureTextEntry autoCapitalize="none" error={fieldError('new_password')} />
      <TextField label="Powtórz nowe hasło" value={repeat} onChangeText={setRepeat} secureTextEntry autoCapitalize="none" error={fieldError('repeat')} />
      <FormError message={error?.formMessage(['old_password', 'new_password'])} />
      <Button title="Zmień hasło" onPress={submit} loading={change.isPending} />
    </Screen>
  );
}
