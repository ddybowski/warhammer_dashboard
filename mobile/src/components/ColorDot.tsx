import { View } from 'react-native';

import { useTheme } from '@/theme';

/** Kolorowa kropka farby (HEX z katalogu). Bez koloru – pusty kontur. */
export function ColorDot({ hex, size = 20 }: { hex?: string | null; size?: number }) {
  const { colors } = useTheme();
  return (
    <View
      style={{
        width: size,
        height: size,
        borderRadius: size / 2,
        backgroundColor: hex || 'transparent',
        borderWidth: 1,
        borderColor: colors.border,
      }}
    />
  );
}
