import { Ionicons } from '@expo/vector-icons';
import { useState, type ReactNode } from 'react';
import { ActivityIndicator, FlatList, Modal, Pressable, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useDebounce } from '@/hooks/useDebounce';
import type { ListResult } from '@/hooks/useInfiniteList';
import { useTheme } from '@/theme';

import { ErrorView } from './ErrorView';

type Props<T> = {
  visible: boolean;
  title: string;
  placeholder?: string;
  onClose: () => void;
  onSelect: (item: T) => void;
  /** Hook wyszukujący – dostaje zdebounce'owaną frazę i informację, czy okno jest otwarte. */
  useSearch: (term: string, enabled: boolean) => ListResult<T>;
  keyExtractor: (item: T) => string;
  renderItem: (item: T) => ReactNode;
  /** Dodatkowa akcja pod polem wyszukiwania, np. „Nie ma mojej figurki”. */
  footer?: (context: { term: string; close: () => void }) => ReactNode;
  emptyText?: string;
  closeOnSelect?: boolean;
};

/** Ogólne okno z wyszukiwarką (debounce) i listą wyników z doczytywaniem stron. */
export function SearchPicker<T>({
  visible,
  title,
  placeholder = 'Szukaj…',
  onClose,
  onSelect,
  useSearch,
  keyExtractor,
  renderItem,
  footer,
  emptyText = 'Brak wyników.',
  closeOnSelect = true,
}: Props<T>) {
  const { colors, spacing, radius, typography } = useTheme();
  const [term, setTerm] = useState('');
  const debounced = useDebounce(term.trim(), 350);
  const list = useSearch(debounced, visible);

  const close = () => {
    setTerm('');
    onClose();
  };

  return (
    <Modal visible={visible} animationType="slide" onRequestClose={close}>
      <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['top', 'bottom']}>
        <View
          style={{
            flexDirection: 'row',
            alignItems: 'center',
            padding: spacing.lg,
            gap: spacing.md,
            borderBottomWidth: 1,
            borderBottomColor: colors.border,
          }}
        >
          <Text style={[typography.heading, { color: colors.text, flex: 1 }]}>{title}</Text>
          <Pressable onPress={close} accessibilityRole="button" accessibilityLabel="Zamknij" hitSlop={8}>
            <Ionicons name="close" size={26} color={colors.text} />
          </Pressable>
        </View>

        <View style={{ padding: spacing.lg, gap: spacing.md }}>
          <TextInput
            value={term}
            onChangeText={setTerm}
            placeholder={placeholder}
            placeholderTextColor={colors.textMuted}
            autoCorrect={false}
            autoCapitalize="none"
            style={[
              typography.body,
              {
                color: colors.text,
                backgroundColor: colors.inputBackground,
                borderColor: colors.border,
                borderWidth: 1,
                borderRadius: radius.md,
                paddingHorizontal: spacing.md,
                paddingVertical: spacing.md,
              },
            ]}
          />
          {footer?.({ term, close })}
        </View>

        {list.error ? (
          <ErrorView error={list.error} onRetry={list.refetch} />
        ) : list.isLoading ? (
          <ActivityIndicator style={{ marginTop: spacing.xl }} color={colors.accent} />
        ) : (
          <FlatList
            data={list.items}
            keyExtractor={keyExtractor}
            keyboardShouldPersistTaps="handled"
            onEndReached={list.fetchNextPage}
            onEndReachedThreshold={0.4}
            ListEmptyComponent={
              <Text style={[typography.body, { color: colors.textMuted, textAlign: 'center', padding: spacing.xl }]}>
                {emptyText}
              </Text>
            }
            ListFooterComponent={list.isFetchingNextPage ? <ActivityIndicator color={colors.accent} /> : undefined}
            renderItem={({ item }) => (
              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  onSelect(item);
                  if (closeOnSelect) close();
                }}
                style={({ pressed }) => ({
                  paddingVertical: spacing.md,
                  paddingHorizontal: spacing.lg,
                  backgroundColor: pressed ? colors.surfaceAlt : colors.surface,
                  borderBottomWidth: 1,
                  borderBottomColor: colors.border,
                })}
              >
                {renderItem(item)}
              </Pressable>
            )}
          />
        )}
      </SafeAreaView>
    </Modal>
  );
}
