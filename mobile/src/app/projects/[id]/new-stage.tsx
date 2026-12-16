import { Stack, useLocalSearchParams, useRouter } from 'expo-router';

import { Screen } from '@/components/Screen';
import { StageForm } from '@/components/StageForm';
import { useStageMutations } from '@/hooks/useStageMutations';

export default function NewStageScreen() {
  const router = useRouter();
  const projectId = Number(useLocalSearchParams<{ id: string }>().id);
  const { create } = useStageMutations(projectId);

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Nowy etap' }} />
      <StageForm
        submitLabel="Dodaj etap"
        loading={create.isPending}
        error={create.error}
        onSubmit={(values) => create.mutate(values, { onSuccess: () => router.back() })}
      />
    </Screen>
  );
}
