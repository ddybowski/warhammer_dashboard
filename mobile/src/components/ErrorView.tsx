import { Ionicons } from '@expo/vector-icons';
import { Text, View } from 'react-native';

import { errorMessage } from '@/api/errors';
import { useTheme } from '@/theme';

import { Button } from './Button';

export function ErrorView({ error, onRetry }: { error?: unknown; onRetry?: () => void }) {
  const { colors, spacing, typography } = useTheme();
  return (
    <View style={{ alignItems: 'center', justifyContent: 'center', padding: spacing.xl, gap: spacing.md, flex: 1 }}>
      <Ionicons name="alert-circle-outline" size={48} color={colors.danger} />
      <Text style={[typography.heading, { color: colors.text }]}>Coś poszło nie tak</Text>
      <Text style={[typography.body, { color: colors.textMuted, textAlign: 'center' }]}>
        {error ? errorMessage(error) : 'Nie udało się pobrać danych.'}
      </Text>
      {onRetry ? <Button title="Spróbuj ponownie" onPress={onRetry} /> : null}
    </View>
  );
}
