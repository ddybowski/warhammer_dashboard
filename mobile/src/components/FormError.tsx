import { Text } from 'react-native';

import { useTheme } from '@/theme';

export function FormError({ message }: { message?: string | null }) {
  const { colors, typography } = useTheme();
  if (!message) return null;
  return <Text style={[typography.body, { color: colors.danger }]}>{message}</Text>;
}
