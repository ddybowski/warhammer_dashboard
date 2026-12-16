import { Switch, Text, View } from 'react-native';

import { useTheme } from '@/theme';

type Props = { label: string; value: boolean; onValueChange: (value: boolean) => void; hint?: string };

export function SwitchRow({ label, value, onValueChange, hint }: Props) {
  const { colors, spacing, typography } = useTheme();
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
      <View style={{ flex: 1 }}>
        <Text style={[typography.body, { color: colors.text }]}>{label}</Text>
        {hint ? <Text style={[typography.caption, { color: colors.textMuted }]}>{hint}</Text> : null}
      </View>
      <Switch
        value={value}
        onValueChange={onValueChange}
        trackColor={{ true: colors.accent, false: colors.border }}
        thumbColor="#FFFFFF"
      />
    </View>
  );
}
