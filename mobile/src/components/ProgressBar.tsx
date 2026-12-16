import { Text, View } from 'react-native';

import { useTheme } from '@/theme';

export function ProgressBar({ done, total }: { done: number; total: number }) {
  const { colors, spacing, radius, typography } = useTheme();
  const ratio = total > 0 ? Math.min(1, done / total) : 0;
  return (
    <View style={{ gap: spacing.xs }}>
      <View style={{ height: 6, borderRadius: radius.pill, backgroundColor: colors.surfaceAlt, overflow: 'hidden' }}>
        <View style={{ width: `${ratio * 100}%`, height: '100%', backgroundColor: colors.accent }} />
      </View>
      <Text style={[typography.caption, { color: colors.textMuted }]}>
        {total > 0 ? `${done} z ${total} kroków` : 'Brak kroków'}
      </Text>
    </View>
  );
}
