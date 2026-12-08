import { useState } from 'react';
import { Modal, Pressable, Text, View } from 'react-native';

import type { Category, Tool } from '@/api/types';
import { ApiError } from '@/api/errors';
import { TOOL_CATEGORIES, TOOL_CATEGORY_LABELS } from '@/constants/labels';
import { useCreateTool } from '@/hooks/useCatalogSearch';
import { useTheme } from '@/theme';

import { Button } from './Button';
import { Chips } from './Chips';
import { FormError } from './FormError';
import { TextField } from './TextField';

type Props = {
  visible: boolean;
  onClose: () => void;
  onCreated: (tool: Tool) => void;
};

/** Okno „Dodaj własne narzędzie” (POST /api/catalog/tools/). */
export function CustomToolModal({ visible, onClose, onCreated }: Props) {
  const { colors, spacing, radius, typography } = useTheme();
  const create = useCreateTool();
  const [name, setName] = useState('');
  const [category, setCategory] = useState<Category>('brush');
  const [error, setError] = useState<ApiError | null>(null);
  const [localError, setLocalError] = useState('');

  const close = () => {
    setName('');
    setError(null);
    setLocalError('');
    onClose();
  };

  const submit = () => {
    if (!name.trim()) {
      setLocalError('Podaj nazwę narzędzia.');
      return;
    }
    setLocalError('');
    setError(null);
    create.mutate(
      { name: name.trim(), category },
      {
        onSuccess: (tool) => {
          onCreated(tool);
          close();
        },
        onError: (e) => setError(e instanceof ApiError ? e : new ApiError(e.message)),
      },
    );
  };

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={close}>
      <Pressable
        onPress={close}
        style={{ flex: 1, backgroundColor: colors.overlay, justifyContent: 'center', padding: spacing.lg }}
      >
        <Pressable
          onPress={() => undefined}
          style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.md }}
        >
          <Text style={[typography.heading, { color: colors.text }]}>Dodaj własne narzędzie</Text>
          <TextField
            label="Nazwa"
            value={name}
            onChangeText={setName}
            placeholder="np. Pędzel rozmiar 1"
            error={localError || error?.fieldErrors.name}
          />
          <Chips
            label="Kategoria"
            value={category}
            onChange={setCategory}
            options={TOOL_CATEGORIES.map((value) => ({ value, label: TOOL_CATEGORY_LABELS[value] }))}
          />
          <View>
            <FormError message={error?.formMessage(['name'])} />
          </View>
          <View style={{ flexDirection: 'row', gap: spacing.sm, justifyContent: 'flex-end' }}>
            <Button title="Anuluj" variant="secondary" onPress={close} />
            <Button title="Dodaj" onPress={submit} loading={create.isPending} />
          </View>
        </Pressable>
      </Pressable>
    </Modal>
  );
}
