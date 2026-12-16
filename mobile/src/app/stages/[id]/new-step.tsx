import { Stack, useLocalSearchParams, useRouter } from 'expo-router';

import { Screen } from '@/components/Screen';
import { StepForm } from '@/components/StepForm';
import { useCreateStep } from '@/hooks/useStepMutations';

export default function NewStepScreen() {
  const router = useRouter();
  const stageId = Number(useLocalSearchParams<{ id: string }>().id);
  const create = useCreateStep(stageId);

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Nowy krok' }} />
      <StepForm
        submitLabel="Dodaj krok"
        loading={create.isPending}
        error={create.error}
        onSubmit={(payload) => create.mutate(payload, { onSuccess: () => router.back() })}
      />
    </Screen>
  );
}
