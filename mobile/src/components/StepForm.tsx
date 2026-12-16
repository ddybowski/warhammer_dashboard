import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import { Alert, Pressable, Text, View } from 'react-native';

import { errorMessage, toApiError } from '@/api/errors';
import type { Paint, Step, StepWritePayload, Tool } from '@/api/types';
import { TOOL_CATEGORY_LABELS } from '@/constants/labels';
import { usePaintSearch, useTechniques, useToolSearch } from '@/hooks/useCatalogSearch';
import { pickImage } from '@/hooks/useImagePicker';
import { useStepForm } from '@/hooks/useStepForm';
import { useStepMutations } from '@/hooks/useStepMutations';
import { useTheme } from '@/theme';

import { Button } from './Button';
import { Chips } from './Chips';
import { confirm } from './ConfirmDialog';
import { CustomToolModal } from './CustomToolModal';
import { FormError } from './FormError';
import { PaintLabel } from './PaintLabel';
import { PhotoGallery } from './PhotoGallery';
import { ReorderButtons } from './ReorderButtons';
import { SearchPicker } from './SearchPicker';
import { SectionTitle } from './SectionTitle';
import { SwitchRow } from './SwitchRow';
import { TextField } from './TextField';

type Props = {
  /** Brak = nowy krok. */
  step?: Step;
  submitLabel: string;
  loading: boolean;
  error: unknown;
  onSubmit: (payload: StepWritePayload) => void;
  onDelete?: () => void;
};

function StepPhotos({ step }: { step: Step }) {
  const { spacing } = useTheme();
  const { uploadPhoto, removePhoto } = useStepMutations(step.id);

  const add = async () => {
    const image = await pickImage();
    if (!image) return;
    uploadPhoto.mutate(image, { onError: (e) => Alert.alert('Nie udało się dodać zdjęcia', errorMessage(e)) });
  };

  return (
    <View style={{ gap: spacing.sm }}>
      <SectionTitle title="Zdjęcia" />
      <PhotoGallery
        photos={step.photos}
        onAdd={add}
        adding={uploadPhoto.isPending}
        onDelete={async (photo) => {
          if (await confirm({ title: 'Usunąć zdjęcie?', confirmLabel: 'Usuń', destructive: true })) {
            removePhoto.mutate(photo.id, { onError: (e) => Alert.alert('Błąd', errorMessage(e)) });
          }
        }}
      />
    </View>
  );
}

export function StepForm({ step, submitLabel, loading, error, onSubmit, onDelete }: Props) {
  const { colors, spacing, radius, typography } = useTheme();
  const form = useStepForm(step);
  const { values, set } = form;
  const techniques = useTechniques();
  const [paintPicker, setPaintPicker] = useState(false);
  const [toolPicker, setToolPicker] = useState(false);
  const [customTool, setCustomTool] = useState(false);
  const apiError = toApiError(error);

  return (
    <View style={{ gap: spacing.lg }}>
      <View style={{ gap: spacing.sm }}>
        <SectionTitle title="Farby" />
        {values.paints.map((entry, index) => (
          <View
            key={`${entry.paint.id}-${index}`}
            style={{
              gap: spacing.sm,
              padding: spacing.md,
              borderRadius: radius.md,
              borderWidth: 1,
              borderColor: colors.border,
              backgroundColor: colors.surface,
            }}
          >
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
              <PaintLabel paint={entry.paint} />
              <ReorderButtons
                label="farbę"
                onUp={index > 0 ? () => form.movePaint(index, -1) : undefined}
                onDown={index < values.paints.length - 1 ? () => form.movePaint(index, 1) : undefined}
              />
              <Pressable
                onPress={() => form.removePaint(index)}
                hitSlop={8}
                accessibilityRole="button"
                accessibilityLabel="Usuń farbę"
              >
                <Ionicons name="close-circle" size={24} color={colors.danger} />
              </Pressable>
            </View>
            <TextField
              value={entry.note}
              onChangeText={(text) => form.setPaintNote(index, text)}
              placeholder="Uwaga, np. 1:1"
              maxLength={100}
            />
          </View>
        ))}
        {values.paints.length === 0 ? (
          <Text style={[typography.body, { color: colors.textMuted }]}>Nie wybrano jeszcze farb.</Text>
        ) : null}
        <Button title="Dodaj farbę" variant="secondary" onPress={() => setPaintPicker(true)} />
        {apiError?.fieldErrors.paints ? (
          <Text style={[typography.caption, { color: colors.danger }]}>{apiError.fieldErrors.paints}</Text>
        ) : null}
      </View>

      <SearchPicker<Paint>
        visible={paintPicker}
        title="Farba z katalogu"
        placeholder="Szukaj farby lub marki…"
        onClose={() => setPaintPicker(false)}
        onSelect={form.addPaint}
        useSearch={usePaintSearch}
        keyExtractor={(item) => String(item.id)}
        renderItem={(item) => <PaintLabel paint={item} />}
        emptyText="Nie znaleziono farby."
      />

      <View style={{ gap: spacing.sm }}>
        <Chips<number | null>
          label="Technika"
          value={values.techniqueId}
          onChange={set.techniqueId}
          options={[
            { value: null, label: 'Brak' },
            ...(techniques.data ?? []).map((t) => ({ value: t.id as number | null, label: t.name })),
          ]}
        />
        {techniques.isError ? (
          <Text style={[typography.caption, { color: colors.danger }]}>Nie udało się pobrać listy technik.</Text>
        ) : null}
        {apiError?.fieldErrors.technique ? (
          <Text style={[typography.caption, { color: colors.danger }]}>{apiError.fieldErrors.technique}</Text>
        ) : null}
      </View>

      <TextField label="Notatka" value={values.note} onChangeText={set.note} multiline error={apiError?.fieldErrors.note} />

      <View style={{ gap: spacing.sm }}>
        <SectionTitle title="Narzędzia" />
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
          {values.tools.map((tool) => (
            <Pressable
              key={tool.id}
              onPress={() => form.removeTool(tool.id)}
              accessibilityRole="button"
              accessibilityLabel={`Usuń narzędzie ${tool.name}`}
              style={{
                flexDirection: 'row',
                alignItems: 'center',
                gap: spacing.xs,
                paddingHorizontal: spacing.md,
                paddingVertical: spacing.sm,
                borderRadius: radius.pill,
                backgroundColor: colors.accentSoft,
              }}
            >
              <Text style={[typography.label, { color: colors.accent, fontWeight: '500' }]}>{tool.name}</Text>
              <Ionicons name="close" size={16} color={colors.accent} />
            </Pressable>
          ))}
        </View>
        {values.tools.length === 0 ? (
          <Text style={[typography.body, { color: colors.textMuted }]}>Nie wybrano narzędzi.</Text>
        ) : null}
        <Button title="Dodaj narzędzie" variant="secondary" onPress={() => setToolPicker(true)} />
      </View>

      <SearchPicker<Tool>
        visible={toolPicker}
        title="Narzędzie"
        placeholder="Szukaj narzędzia…"
        onClose={() => setToolPicker(false)}
        onSelect={form.addTool}
        useSearch={useToolSearch}
        keyExtractor={(item) => String(item.id)}
        emptyText="Nie znaleziono narzędzia."
        footer={({ close }) => (
          <Button
            title="Dodaj własne narzędzie"
            variant="secondary"
            onPress={() => {
              close();
              setCustomTool(true);
            }}
          />
        )}
        renderItem={(item) => (
          <View>
            <Text style={[typography.body, { color: colors.text }]}>{item.name}</Text>
            <Text style={[typography.caption, { color: colors.textMuted }]}>
              {TOOL_CATEGORY_LABELS[item.category ?? 'other']}
              {item.is_custom ? ' · własne' : ''}
            </Text>
          </View>
        )}
      />
      <CustomToolModal visible={customTool} onClose={() => setCustomTool(false)} onCreated={form.addTool} />

      <SwitchRow label="Zrobione" value={values.isDone} onValueChange={set.isDone} />

      {step ? (
        <StepPhotos step={step} />
      ) : (
        <Text style={[typography.caption, { color: colors.textMuted }]}>Zdjęcia dodasz po zapisaniu kroku.</Text>
      )}

      <FormError message={apiError?.formMessage(['paints', 'technique', 'note'])} />
      <Button title={submitLabel} onPress={() => onSubmit(form.toPayload())} loading={loading} />
      {onDelete ? <Button title="Usuń krok" variant="danger" onPress={onDelete} /> : null}
    </View>
  );
}
