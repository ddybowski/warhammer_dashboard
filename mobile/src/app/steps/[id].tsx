import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { Alert } from 'react-native';

import { errorMessage } from '@/api/errors';
import { confirm } from '@/components/ConfirmDialog';
import { ErrorView } from '@/components/ErrorView';
import { LoadingView } from '@/components/LoadingView';
import { Screen } from '@/components/Screen';
import { StepForm } from '@/components/StepForm';
import { useStep, useStepMutations } from '@/hooks/useStepMutations';

export default function EditStepScreen() {
  const router = useRouter();
  const id = Number(useLocalSearchParams<{ id: string }>().id);
  const step = useStep(id);
  const { update, remove } = useStepMutations(id);

  if (step.isLoading) return <LoadingView />;
  if (step.error || !step.data) return <ErrorView error={step.error} onRetry={() => void step.refetch()} />;

  const onDelete = async () => {
    const ok = await confirm({
      title: 'Usunąć krok?',
      message: 'Krok zostanie trwale usunięty.',
      confirmLabel: 'Usuń',
      destructive: true,
    });
    if (ok) {
      remove.mutate(undefined, {
        onSuccess: () => router.back(),
        onError: (e) => Alert.alert('Nie udało się usunąć', errorMessage(e)),
      });
    }
  };

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Edytuj krok' }} />
      <StepForm
        step={step.data}
        submitLabel="Zapisz"
        loading={update.isPending}
        error={update.error}
        onSubmit={(payload) => update.mutate(payload, { onSuccess: () => router.back() })}
        onDelete={onDelete}
      />
    </Screen>
  );
}
