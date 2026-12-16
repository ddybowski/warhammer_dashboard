import { Ionicons } from '@expo/vector-icons';
import { Image } from 'expo-image';
import { View } from 'react-native';

import { useTheme } from '@/theme';

export function Avatar({ uri, size = 96 }: { uri?: string | null; size?: number }) {
  const { colors } = useTheme();
  const common = { width: size, height: size, borderRadius: size / 2 };
  if (uri) return <Image source={{ uri }} style={[common, { backgroundColor: colors.surfaceAlt }]} contentFit="cover" />;
  return (
    <View style={[common, { backgroundColor: colors.surfaceAlt, alignItems: 'center', justifyContent: 'center' }]}>
      <Ionicons name="person" size={size / 2} color={colors.textMuted} />
    </View>
  );
}
