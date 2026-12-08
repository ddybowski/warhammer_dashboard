import type { ReactNode } from 'react';
import { Text, View } from 'react-native';

import { useTheme } from '@/theme';

export function SectionTitle({ title, right }: { title: string; right?: ReactNode }) {
  const { colors, spacing, typography } = useTheme();
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md }}>
      <Text style={[typography.heading, { color: colors.text, flexShrink: 1 }]}>{title}</Text>
      {right}
    </View>
  );
}
