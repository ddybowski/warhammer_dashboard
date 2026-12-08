import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import { ActivityIndicator, FlatList, Pressable, View } from 'react-native';

import type { ProjectStatus } from '@/api/types';
import { Chips } from '@/components/Chips';
import { EmptyState } from '@/components/EmptyState';
import { ErrorView } from '@/components/ErrorView';
import { LoadingView } from '@/components/LoadingView';
import { ProjectCard } from '@/components/ProjectCard';
import { Screen } from '@/components/Screen';
import { PROJECT_STATUSES, PROJECT_STATUS_LABELS } from '@/constants/labels';
import { useProjects } from '@/hooks/useProjects';
import { useTheme } from '@/theme';

type Filter = ProjectStatus | 'all';

export default function ProjectsScreen() {
  const { colors, spacing } = useTheme();
  const router = useRouter();
  const [filter, setFilter] = useState<Filter>('all');
  const list = useProjects(filter === 'all' ? undefined : filter);

  return (
    <Screen padded={false}>
      <View style={{ padding: spacing.lg, paddingBottom: spacing.sm }}>
        <Chips<Filter>
          value={filter}
          onChange={setFilter}
          options={[
            { value: 'all', label: 'Wszystkie' },
            ...PROJECT_STATUSES.map((value) => ({ value, label: PROJECT_STATUS_LABELS[value] })),
          ]}
        />
      </View>

      {list.isLoading ? (
        <LoadingView />
      ) : list.error ? (
        <ErrorView error={list.error} onRetry={list.refetch} />
      ) : (
        <FlatList
          data={list.items}
          keyExtractor={(item) => String(item.id)}
          contentContainerStyle={{ padding: spacing.lg, paddingTop: spacing.sm, gap: spacing.md, paddingBottom: 96, flexGrow: 1 }}
          refreshing={list.isRefetching}
          onRefresh={list.refetch}
          onEndReached={list.fetchNextPage}
          onEndReachedThreshold={0.4}
          ListEmptyComponent={
            <EmptyState
              icon="color-palette-outline"
              title={filter === 'all' ? 'Nie masz jeszcze projektów' : 'Brak projektów o tym statusie'}
              message={filter === 'all' ? 'Załóż pierwszy projekt i zaplanuj malowanie figurki.' : undefined}
              actionLabel={filter === 'all' ? 'Nowy projekt' : undefined}
              onAction={() => router.push('/projects/new')}
            />
          }
          ListFooterComponent={list.isFetchingNextPage ? <ActivityIndicator color={colors.accent} /> : undefined}
          renderItem={({ item }) => <ProjectCard project={item} onPress={() => router.push(`/projects/${item.id}`)} />}
        />
      )}

      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Nowy projekt"
        onPress={() => router.push('/projects/new')}
        style={({ pressed }) => ({
          position: 'absolute',
          right: spacing.lg,
          bottom: spacing.lg,
          width: 56,
          height: 56,
          borderRadius: 28,
          backgroundColor: colors.accent,
          alignItems: 'center',
          justifyContent: 'center',
          opacity: pressed ? 0.85 : 1,
          elevation: 4,
          shadowColor: '#000',
          shadowOpacity: 0.25,
          shadowRadius: 4,
          shadowOffset: { width: 0, height: 2 },
        })}
      >
        <Ionicons name="add" size={30} color={colors.accentText} />
      </Pressable>
    </Screen>
  );
}
