import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { Alert, Text, View } from 'react-native';

import { errorMessage } from '@/api/errors';
import type { Step } from '@/api/types';
import { VISIBILITY_LABELS } from '@/constants/labels';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { confirm } from '@/components/ConfirmDialog';
import { EmptyState } from '@/components/EmptyState';
import { ErrorView } from '@/components/ErrorView';
import { LoadingView } from '@/components/LoadingView';
import { PhotoGallery } from '@/components/PhotoGallery';
import { ProgressBar } from '@/components/ProgressBar';
import { moveId } from '@/components/ReorderButtons';
import { Screen } from '@/components/Screen';
import { SectionTitle } from '@/components/SectionTitle';
import { StageCard } from '@/components/StageCard';
import { StatusBadge } from '@/components/StatusBadge';
import { pickImage } from '@/hooks/useImagePicker';
import { useCopyProject, useDeleteProject, useProject, useProjectPhotos } from '@/hooks/useProjects';
import { useStageMutations } from '@/hooks/useStageMutations';
import { useProjectStepActions } from '@/hooks/useStepMutations';
import { useTheme } from '@/theme';

const showError = (title: string) => (error: unknown) => Alert.alert(title, errorMessage(error));

export default function ProjectDetailScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const id = Number(useLocalSearchParams<{ id: string }>().id);

  const query = useProject(id);
  const photos = useProjectPhotos(id);
  const deleteProject = useDeleteProject();
  const copyProject = useCopyProject();
  const stages = useStageMutations(id);
  const stepActions = useProjectStepActions(id);

  if (query.isLoading) return <LoadingView />;
  const project = query.data;
  if (query.error || !project) return <ErrorView error={query.error} onRetry={() => void query.refetch()} />;

  const addPhoto = async () => {
    const image = await pickImage();
    if (image) photos.upload.mutate(image, { onError: showError('Nie udało się dodać zdjęcia') });
  };

  const onDelete = async () => {
    const ok = await confirm({
      title: 'Usunąć projekt?',
      message: `Projekt „${project.name}” wraz z etapami, krokami i zdjęciami zostanie usunięty.`,
      confirmLabel: 'Usuń',
      destructive: true,
    });
    if (ok) deleteProject.mutate(id, { onSuccess: () => router.back(), onError: showError('Nie udało się usunąć') });
  };

  const onCopy = () =>
    copyProject.mutate(id, {
      onSuccess: (copy) => router.replace(`/projects/${copy.id}`),
      onError: showError('Nie udało się skopiować'),
    });

  const moveStage = (index: number, delta: -1 | 1) => {
    const ids = project.stages.map((s) => s.id);
    stages.reorder.mutate(moveId(ids, index, delta), { onError: showError('Nie udało się zmienić kolejności') });
  };

  const moveStep = (stageId: number, steps: Step[], step: Step, delta: -1 | 1) => {
    const ids = steps.map((s) => s.id);
    stepActions.reorder.mutate(
      { stageId, ids: moveId(ids, ids.indexOf(step.id), delta) },
      { onError: showError('Nie udało się zmienić kolejności') },
    );
  };

  const subtitle = (project.quantity ?? 1) > 1 ? `${project.miniature_name} · ${project.quantity} szt.` : project.miniature_name;

  return (
    <Screen scroll refreshing={query.isRefetching} onRefresh={() => void query.refetch()}>
      <Stack.Screen options={{ title: project.name }} />

      <Card>
        <Text style={[typography.title, { color: colors.text }]}>{project.name}</Text>
        <Text style={[typography.body, { color: colors.textMuted }]}>{subtitle}</Text>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
          <StatusBadge status={project.status ?? 'planned'} />
          <Text style={[typography.caption, { color: colors.textMuted }]}>
            {VISIBILITY_LABELS[project.visibility ?? 'private']}
          </Text>
        </View>
        <ProgressBar done={project.progress.done} total={project.progress.total} />
        {project.started_at || project.finished_at ? (
          <Text style={[typography.caption, { color: colors.textMuted }]}>
            {project.started_at ? `Start: ${project.started_at}` : ''}
            {project.started_at && project.finished_at ? ' · ' : ''}
            {project.finished_at ? `Koniec: ${project.finished_at}` : ''}
          </Text>
        ) : null}
        {project.description ? <Text style={[typography.body, { color: colors.text }]}>{project.description}</Text> : null}
        <View style={{ flexDirection: 'row', gap: spacing.sm, flexWrap: 'wrap' }}>
          <Button title="Edytuj" variant="secondary" small onPress={() => router.push(`/projects/${id}/edit`)} />
          <Button title="Kopiuj jako szablon" variant="secondary" small onPress={onCopy} loading={copyProject.isPending} />
          <Button title="Usuń" variant="danger" small onPress={onDelete} loading={deleteProject.isPending} />
        </View>
      </Card>

      <View style={{ gap: spacing.sm }}>
        <SectionTitle title="Zdjęcia" />
        <PhotoGallery
          photos={project.photos}
          onAdd={addPhoto}
          adding={photos.upload.isPending}
          onSetCover={(photo) => photos.setCover.mutate(photo.id, { onError: showError('Błąd') })}
          onDelete={async (photo) => {
            if (await confirm({ title: 'Usunąć zdjęcie?', confirmLabel: 'Usuń', destructive: true })) {
              photos.remove.mutate(photo.id, { onError: showError('Błąd') });
            }
          }}
        />
      </View>

      <SectionTitle title="Etapy" />
      {project.stages.length === 0 ? (
        <EmptyState
          icon="layers-outline"
          title="Brak etapów"
          message="Dodaj etap (np. Kaptur, Pancerz), a potem kroki malowania."
        />
      ) : null}
      {project.stages.map((stage, index) => (
        <StageCard
          key={stage.id}
          stage={stage}
          index={index}
          count={project.stages.length}
          onEdit={() => router.push(`/stages/${stage.id}`)}
          onMove={(delta) => moveStage(index, delta)}
          onAddStep={() => router.push(`/stages/${stage.id}/new-step`)}
          onOpenStep={(step) => router.push(`/steps/${step.id}`)}
          onToggleStep={(step) =>
            stepActions.toggleDone.mutate(
              { stepId: step.id, isDone: !step.is_done },
              { onError: showError('Nie udało się zapisać kroku') },
            )
          }
          onMoveStep={(step, delta) => moveStep(stage.id, stage.steps, step, delta)}
        />
      ))}
      <Button title="Dodaj etap" onPress={() => router.push(`/projects/${id}/new-stage`)} />
    </Screen>
  );
}
