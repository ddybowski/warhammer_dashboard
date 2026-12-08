import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { Alert } from 'react-native';

import { errorMessage } from '@/api/errors';
import { confirm } from '@/components/ConfirmDialog';
import { ErrorView } from '@/components/ErrorView';
import { LoadingView } from '@/components/LoadingView';
import { Screen } from '@/components/Screen';
import { StageForm } from '@/components/StageForm';
import { useStage, useStageMutations } from '@/hooks/useStageMutations';

export default function EditStageScreen() {
  const router = useRouter();
  const id = Number(useLocalSearchParams<{ id: string }>().id);
  const stage = useStage(id);
  const { update, remove } = useStageMutations();

  if (stage.isLoading) return <LoadingView />;
  if (stage.error || !stage.data) return <ErrorView error={stage.error} onRetry={() => void stage.refetch()} />;

  const onDelete = async () => {
    const ok = await confirm({
      title: 'Usunąć etap?',
      message: `Etap „${stage.data.name}” razem z jego krokami zostanie usunięty.`,
      confirmLabel: 'Usuń',
      destructive: true,
    });
    if (ok) {
      remove.mutate(id, {
        onSuccess: () => router.back(),
        onError: (e) => Alert.alert('Nie udało się usunąć', errorMessage(e)),
      });
    }
  };

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Edytuj etap' }} />
      <StageForm
        initial={{ name: stage.data.name, description: stage.data.description ?? '' }}
        submitLabel="Zapisz"
        loading={update.isPending}
        error={update.error}
        onSubmit={(values) => update.mutate({ id, payload: values }, { onSuccess: () => router.back() })}
        onDelete={onDelete}
      />
    </Screen>
  );
}
