import { Stack, useRouter } from 'expo-router';
import { useState } from 'react';

import { toApiError } from '@/api/errors';
import { Button } from '@/components/Button';
import { FormError } from '@/components/FormError';
import { LoadingView } from '@/components/LoadingView';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';
import { useProfile } from '@/hooks/useProfile';

export default function ProfileEditScreen() {
  const router = useRouter();
  const { user, update } = useProfile();
  const [username, setUsername] = useState(user?.username ?? '');
  const [displayName, setDisplayName] = useState(user?.display_name ?? '');
  const [bio, setBio] = useState(user?.bio ?? '');
  const [localError, setLocalError] = useState('');
  const error = toApiError(update.error);

  if (!user) return <LoadingView />;

  const submit = () => {
    if (!username.trim()) {
      setLocalError('Podaj nick.');
      return;
    }
    setLocalError('');
    update.mutate(
      { username: username.trim(), display_name: displayName.trim(), bio: bio.trim() },
      { onSuccess: () => router.back() },
    );
  };

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Edytuj profil' }} />
      <TextField
        label="Nick"
        value={username}
        onChangeText={setUsername}
        autoCapitalize="none"
        autoCorrect={false}
        error={localError || error?.fieldErrors.username}
      />
      <TextField label="Wyświetlana nazwa" value={displayName} onChangeText={setDisplayName} error={error?.fieldErrors.display_name} />
      <TextField label="O mnie" value={bio} onChangeText={setBio} multiline error={error?.fieldErrors.bio} />
      <FormError message={error?.formMessage(['username', 'display_name', 'bio'])} />
      <Button title="Zapisz" onPress={submit} loading={update.isPending} />
    </Screen>
  );
}
