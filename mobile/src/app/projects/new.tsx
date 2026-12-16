import { Stack, useRouter } from 'expo-router';

import { ProjectForm } from '@/components/ProjectForm';
import { Screen } from '@/components/Screen';
import { useCreateProject } from '@/hooks/useProjects';

export default function NewProjectScreen() {
  const router = useRouter();
  const create = useCreateProject();

  return (
    <Screen scroll>
      <Stack.Screen options={{ title: 'Nowy projekt' }} />
      <ProjectForm
        submitLabel="Utwórz projekt"
        loading={create.isPending}
        error={create.error}
        onSubmit={(payload) => create.mutate(payload, { onSuccess: (project) => router.replace(`/projects/${project.id}`) })}
      />
    </Screen>
  );
}
