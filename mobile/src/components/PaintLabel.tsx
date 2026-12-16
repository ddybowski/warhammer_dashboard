import { Text, View } from 'react-native';

import type { Paint } from '@/api/types';
import { useTheme } from '@/theme';

import { ColorDot } from './ColorDot';

/** Farba w liście: kropka z kolorem HEX + „marka · linia” i nazwa. */
export function PaintLabel({ paint, note }: { paint: Paint; note?: string }) {
  const { colors, spacing, typography } = useTheme();
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md, flex: 1 }}>
      <ColorDot hex={paint.hex_color} size={24} />
      <View style={{ flex: 1 }}>
        <Text style={[typography.body, { color: colors.text }]}>
          {paint.name}
          {note ? <Text style={{ color: colors.textMuted }}>{`  (${note})`}</Text> : null}
        </Text>
        <Text style={[typography.caption, { color: colors.textMuted }]}>
          {paint.brand} · {paint.range}
        </Text>
      </View>
    </View>
  );
}
