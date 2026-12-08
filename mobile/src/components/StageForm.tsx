import { useState } from 'react';
import { View } from 'react-native';

import { toApiError } from '@/api/errors';
import { useTheme } from '@/theme';

import { Button } from './Button';
import { FormError } from './FormError';
import { TextField } from './TextField';

type Props = {
  initial?: { name: string; description: string };
  submitLabel: string;
  loading: boolean;
  error: unknown;
  onSubmit: (values: { name: string; description: string }) => void;
  onDelete?: () => void;
};

export function StageForm({ initial, submitLabel, loading, error, onSubmit, onDelete }: Props) {
  const { spacing } = useTheme();
  const [name, setName] = useState(initial?.name ?? '');
  const [description, setDescription] = useState(initial?.description ?? '');
  const [nameError, setNameError] = useState('');
  const apiError = toApiError(error);

  const submit = () => {
    if (!name.trim()) {
      setNameError('Podaj nazwę etapu.');
      return;
    }
    setNameError('');
    onSubmit({ name: name.trim(), description: description.trim() });
  };

  return (
    <View style={{ gap: spacing.lg }}>
      <TextField
        label="Nazwa etapu"
        placeholder="np. Kaptur, Pancerz, Skóra"
        value={name}
        onChangeText={setName}
        error={nameError || apiError?.fieldErrors.name}
      />
      <TextField
        label="Opis"
        value={description}
        onChangeText={setDescription}
        multiline
        error={apiError?.fieldErrors.description}
      />
      <FormError message={apiError?.formMessage(['name', 'description'])} />
      <Button title={submitLabel} onPress={submit} loading={loading} />
      {onDelete ? <Button title="Usuń etap" variant="danger" onPress={onDelete} /> : null}
    </View>
  );
}
