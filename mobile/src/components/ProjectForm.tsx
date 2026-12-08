import { useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { toApiError } from '@/api/errors';
import type { Miniature, ProjectDetail, ProjectWritePayload } from '@/api/types';
import { PROJECT_STATUSES, PROJECT_STATUS_LABELS, VISIBILITIES, VISIBILITY_LABELS } from '@/constants/labels';
import { useMiniatureSearch } from '@/hooks/useCatalogSearch';
import { useProjectForm } from '@/hooks/useProjectForm';
import { useTheme } from '@/theme';

import { Button } from './Button';
import { Chips } from './Chips';
import { FormError } from './FormError';
import { SearchPicker } from './SearchPicker';
import { SwitchRow } from './SwitchRow';
import { TextField } from './TextField';

const SHOWN_FIELDS = [
  'name',
  'miniature',
  'custom_miniature_name',
  'quantity',
  'status',
  'visibility',
  'description',
  'started_at',
  'finished_at',
];

type Props = {
  initial?: ProjectDetail;
  submitLabel: string;
  loading: boolean;
  error: unknown;
  onSubmit: (payload: ProjectWritePayload) => void;
};

export function ProjectForm({ initial, submitLabel, loading, error, onSubmit }: Props) {
  const { colors, spacing, radius, typography } = useTheme();
  const form = useProjectForm(initial);
  const { values, set } = form;
  const [pickerOpen, setPickerOpen] = useState(false);
  const [localErrors, setLocalErrors] = useState<ReturnType<typeof form.validate>>({});
  const apiError = toApiError(error);

  const fieldError = (field: keyof typeof localErrors) => localErrors[field] ?? apiError?.fieldErrors[field];

  const submit = () => {
    const errors = form.validate();
    setLocalErrors(errors);
    if (Object.keys(errors).length === 0) onSubmit(form.toPayload());
  };

  return (
    <View style={{ gap: spacing.lg }}>
      <TextField label="Nazwa projektu" value={values.name} onChangeText={set.name} error={fieldError('name')} />

      {values.useCustom ? (
        <View style={{ gap: spacing.md }}>
          <TextField
            label="Własna nazwa figurki"
            value={values.customName}
            onChangeText={set.customName}
            error={fieldError('custom_miniature_name') ?? fieldError('miniature')}
          />
          <SwitchRow
            label="Zgłoś do katalogu"
            hint="Administrator doda tę figurkę do katalogu."
            value={values.requestCatalog}
            onValueChange={set.requestCatalog}
          />
          <Button title="Wybierz figurkę z katalogu" variant="ghost" small onPress={() => set.useCustom(false)} />
        </View>
      ) : (
        <View style={{ gap: spacing.xs }}>
          <Text style={[typography.label, { color: colors.text }]}>Figurka</Text>
          <Pressable
            accessibilityRole="button"
            onPress={() => setPickerOpen(true)}
            style={{
              borderWidth: 1,
              borderColor: fieldError('miniature') ? colors.danger : colors.border,
              backgroundColor: colors.inputBackground,
              borderRadius: radius.md,
              padding: spacing.md,
            }}
          >
            <Text style={[typography.body, { color: values.miniature ? colors.text : colors.textMuted }]}>
              {values.miniature?.name ?? 'Wybierz figurkę z katalogu'}
            </Text>
          </Pressable>
          {fieldError('miniature') ? (
            <Text style={[typography.caption, { color: colors.danger }]}>{fieldError('miniature')}</Text>
          ) : null}
          <Button title="Nie ma mojej figurki" variant="ghost" small onPress={() => set.useCustom(true)} />
        </View>
      )}

      <SearchPicker<Miniature>
        visible={pickerOpen}
        title="Figurka z katalogu"
        placeholder="Szukaj figurki…"
        onClose={() => setPickerOpen(false)}
        onSelect={(item) => {
          set.miniature({ id: item.id, name: item.name });
          set.useCustom(false);
        }}
        useSearch={useMiniatureSearch}
        keyExtractor={(item) => String(item.id)}
        emptyText="Nie znaleziono figurki. Użyj „Nie ma mojej figurki”."
        footer={({ term, close }) => (
          <Button
            title="Nie ma mojej figurki"
            variant="secondary"
            onPress={() => {
              if (term && !values.customName) set.customName(term);
              set.useCustom(true);
              close();
            }}
          />
        )}
        renderItem={(item) => (
          <View>
            <Text style={[typography.body, { color: colors.text }]}>{item.name}</Text>
            <Text style={[typography.caption, { color: colors.textMuted }]}>
              {[item.faction?.name, item.game_system?.name].filter(Boolean).join(' · ')}
            </Text>
          </View>
        )}
      />

      <TextField
        label="Liczba sztuk"
        value={values.quantity}
        onChangeText={set.quantity}
        keyboardType="number-pad"
        error={fieldError('quantity')}
      />

      <Chips
        label="Status"
        value={values.status}
        onChange={set.status}
        options={PROJECT_STATUSES.map((value) => ({ value, label: PROJECT_STATUS_LABELS[value] }))}
      />

      <Chips
        label="Widoczność"
        value={values.visibility}
        onChange={set.visibility}
        options={VISIBILITIES.map((value) => ({ value, label: VISIBILITY_LABELS[value] }))}
      />

      <TextField
        label="Opis"
        value={values.description}
        onChangeText={set.description}
        multiline
        error={fieldError('description')}
      />

      <TextField
        label="Data rozpoczęcia"
        value={values.startedAt}
        onChangeText={set.startedAt}
        placeholder="RRRR-MM-DD"
        keyboardType="numbers-and-punctuation"
        autoCapitalize="none"
        error={fieldError('started_at')}
      />
      <TextField
        label="Data zakończenia"
        value={values.finishedAt}
        onChangeText={set.finishedAt}
        placeholder="RRRR-MM-DD"
        keyboardType="numbers-and-punctuation"
        autoCapitalize="none"
        error={fieldError('finished_at')}
      />

      <FormError message={apiError?.formMessage(SHOWN_FIELDS)} />
      <Button title={submitLabel} onPress={submit} loading={loading} />
    </View>
  );
}
