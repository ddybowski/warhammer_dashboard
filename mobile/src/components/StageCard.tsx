import { Ionicons } from '@expo/vector-icons';
import { Pressable, Text, View } from 'react-native';

import type { Stage, Step } from '@/api/types';
import { useTheme } from '@/theme';

import { Button } from './Button';
import { Card } from './Card';
import { ColorDot } from './ColorDot';
import { ReorderButtons } from './ReorderButtons';

type Props = {
  stage: Stage;
  index: number;
  count: number;
  onEdit: () => void;
  onMove: (delta: -1 | 1) => void;
  onAddStep: () => void;
  onOpenStep: (step: Step) => void;
  onToggleStep: (step: Step) => void;
  onMoveStep: (step: Step, delta: -1 | 1) => void;
};

function StepRow({
  step,
  index,
  count,
  onOpen,
  onToggle,
  onMove,
}: {
  step: Step;
  index: number;
  count: number;
  onOpen: () => void;
  onToggle: () => void;
  onMove: (delta: -1 | 1) => void;
}) {
  const { colors, spacing, typography } = useTheme();
  const summary = [step.technique?.name, step.tools.map((t) => t.name).join(', ')].filter(Boolean).join(' · ');

  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm, paddingVertical: spacing.sm }}>
      <Pressable
        onPress={onToggle}
        hitSlop={8}
        accessibilityRole="checkbox"
        accessibilityState={{ checked: step.is_done }}
        accessibilityLabel="Krok zrobiony"
      >
        <Ionicons
          name={step.is_done ? 'checkbox' : 'square-outline'}
          size={26}
          color={step.is_done ? colors.success : colors.textMuted}
        />
      </Pressable>
      <Pressable onPress={onOpen} accessibilityRole="button" style={{ flex: 1, gap: 2 }}>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: spacing.xs }}>
          {step.paints.map((entry, i) => (
            <View key={`${entry.paint.id}-${i}`} style={{ flexDirection: 'row', alignItems: 'center', gap: 4, marginRight: spacing.sm }}>
              <ColorDot hex={entry.paint.hex_color} size={16} />
              <Text
                style={[
                  typography.body,
                  { color: colors.text, textDecorationLine: step.is_done ? 'line-through' : 'none' },
                ]}
              >
                {entry.paint.name}
                {entry.note ? ` (${entry.note})` : ''}
              </Text>
            </View>
          ))}
          {step.paints.length === 0 ? (
            <Text style={[typography.body, { color: colors.textMuted }]}>Krok bez farb</Text>
          ) : null}
        </View>
        {summary ? <Text style={[typography.caption, { color: colors.textMuted }]}>{summary}</Text> : null}
        {step.note ? (
          <Text style={[typography.caption, { color: colors.textMuted }]} numberOfLines={2}>
            {step.note}
          </Text>
        ) : null}
      </Pressable>
      <ReorderButtons
        label="krok"
        onUp={index > 0 ? () => onMove(-1) : undefined}
        onDown={index < count - 1 ? () => onMove(1) : undefined}
      />
    </View>
  );
}

export function StageCard({ stage, index, count, onEdit, onMove, onAddStep, onOpenStep, onToggleStep, onMoveStep }: Props) {
  const { colors, spacing, typography } = useTheme();
  return (
    <Card>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
        <Pressable onPress={onEdit} accessibilityRole="button" accessibilityLabel="Edytuj etap" style={{ flex: 1 }}>
          <Text style={[typography.heading, { color: colors.text }]}>{index + 1}. {stage.name}</Text>
          {stage.description ? (
            <Text style={[typography.caption, { color: colors.textMuted }]}>{stage.description}</Text>
          ) : null}
        </Pressable>
        <Pressable onPress={onEdit} hitSlop={8} accessibilityRole="button" accessibilityLabel="Edytuj etap">
          <Ionicons name="create-outline" size={22} color={colors.textMuted} />
        </Pressable>
        <ReorderButtons
          label="etap"
          onUp={index > 0 ? () => onMove(-1) : undefined}
          onDown={index < count - 1 ? () => onMove(1) : undefined}
        />
      </View>

      <View>
        {stage.steps.map((step, i) => (
          <StepRow
            key={step.id}
            step={step}
            index={i}
            count={stage.steps.length}
            onOpen={() => onOpenStep(step)}
            onToggle={() => onToggleStep(step)}
            onMove={(delta) => onMoveStep(step, delta)}
          />
        ))}
        {stage.steps.length === 0 ? (
          <Text style={[typography.body, { color: colors.textMuted }]}>Ten etap nie ma jeszcze kroków.</Text>
        ) : null}
      </View>

      <Button title="Dodaj krok" variant="secondary" small onPress={onAddStep} />
    </Card>
  );
}
