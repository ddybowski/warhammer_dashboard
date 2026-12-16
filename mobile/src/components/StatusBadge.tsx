import { Text, View } from 'react-native';

import type { ProjectStatus } from '@/api/types';
import { PROJECT_STATUS_LABELS } from '@/constants/labels';
import { useTheme } from '@/theme';

export function StatusBadge({ status }: { status: ProjectStatus }) {
  const { colors, spacing, radius, typography } = useTheme();
  const color = {
    planned: colors.info,
    in_progress: colors.accent,
    paused: colors.warning,
    completed: colors.success,
  }[status];

  return (
    <View
      style={{
        alignSelf: 'flex-start',
        borderColor: color,
        borderWidth: 1,
        borderRadius: radius.pill,
        paddingHorizontal: spacing.sm,
        paddingVertical: 2,
      }}
    >
      <Text style={[typography.caption, { color, fontWeight: '600' }]}>{PROJECT_STATUS_LABELS[status]}</Text>
    </View>
  );
}
