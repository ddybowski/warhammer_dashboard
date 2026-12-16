import { Ionicons } from '@expo/vector-icons';
import { Image } from 'expo-image';
import { Pressable, Text, View } from 'react-native';

import type { ProjectListItem } from '@/api/types';
import { useTheme } from '@/theme';

import { ProgressBar } from './ProgressBar';
import { StatusBadge } from './StatusBadge';

export function ProjectCard({ project, onPress }: { project: ProjectListItem; onPress: () => void }) {
  const { colors, spacing, radius, typography } = useTheme();
  const subtitle = (project.quantity ?? 1) > 1 ? `${project.miniature_name} · ${project.quantity} szt.` : project.miniature_name;

  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => ({
        flexDirection: 'row',
        gap: spacing.md,
        padding: spacing.md,
        borderRadius: radius.lg,
        borderWidth: 1,
        borderColor: colors.border,
        backgroundColor: pressed ? colors.surfaceAlt : colors.surface,
      })}
    >
      {project.cover ? (
        <Image
          source={{ uri: project.cover }}
          style={{ width: 72, height: 72, borderRadius: radius.md, backgroundColor: colors.surfaceAlt }}
          contentFit="cover"
        />
      ) : (
        <View
          style={{
            width: 72,
            height: 72,
            borderRadius: radius.md,
            backgroundColor: colors.surfaceAlt,
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <Ionicons name="color-palette-outline" size={30} color={colors.textMuted} />
        </View>
      )}
      <View style={{ flex: 1, gap: spacing.xs }}>
        <Text style={[typography.heading, { color: colors.text }]} numberOfLines={1}>
          {project.name}
        </Text>
        <Text style={[typography.caption, { color: colors.textMuted }]} numberOfLines={1}>
          {subtitle}
        </Text>
        <StatusBadge status={project.status ?? 'planned'} />
        <ProgressBar done={project.progress.done} total={project.progress.total} />
      </View>
    </Pressable>
  );
}
