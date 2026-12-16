import { Stack, useLocalSearchParams, useRouter } from 'expo-router';

import { ErrorView } from '@/components/ErrorView';
import { LoadingView } from '@/components/LoadingView';
import { ProjectForm } from '@/components/ProjectForm';
import { Screen } from '@/components/Screen';
import { useProject, useUpdateProject } from '@/hooks/useProjects';

export default function EditProjectScreen() {
  const router = useRouter();
  const id = Number(useLocalSearchParams<{ id: string }>().id);
  const project = useProject(id);
  const update = useUpdateProject(id);

  if (project.isLoading) return <LoadingView />;
  if (project.error || !project.data) return <ErrorView error={project.error} onRetry={() => void project.refetch()} />;

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Edytuj projekt' }} />
      <ProjectForm
        initial={project.data}
        submitLabel="Zapisz zmiany"
        loading={update.isPending}
        error={update.error}
        onSubmit={(payload) => update.mutate(payload, { onSuccess: () => router.back() })}
      />
    </Screen>
  );
}
