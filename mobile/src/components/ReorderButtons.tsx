import { Ionicons } from '@expo/vector-icons';
import { Pressable, View } from 'react-native';

import { useTheme } from '@/theme';

type Props = {
  onUp?: () => void;
  onDown?: () => void;
  disabled?: boolean;
  label?: string;
};

/** Strzałki ↑↓ do zmiany kolejności (bez przeciągania). Brak handlera = strzałka nieaktywna. */
export function ReorderButtons({ onUp, onDown, disabled, label = 'element' }: Props) {
  const { colors, spacing } = useTheme();
  const arrow = (name: 'arrow-up' | 'arrow-down', handler: (() => void) | undefined, text: string) => {
    const off = disabled || !handler;
    return (
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={text}
        disabled={off}
        onPress={handler}
        hitSlop={6}
        style={{ padding: spacing.xs, opacity: off ? 0.3 : 1 }}
      >
        <Ionicons name={name} size={20} color={colors.text} />
      </Pressable>
    );
  };
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center' }}>
      {arrow('arrow-up', onUp, `Przesuń ${label} w górę`)}
      {arrow('arrow-down', onDown, `Przesuń ${label} w dół`)}
    </View>
  );
}

/** Zwraca nową kolejność ID po przesunięciu elementu o `delta` miejsc. */
export function moveId(ids: number[], index: number, delta: -1 | 1): number[] {
  const target = index + delta;
  if (target < 0 || target >= ids.length) return ids;
  const next = [...ids];
  [next[index], next[target]] = [next[target], next[index]];
  return next;
}
