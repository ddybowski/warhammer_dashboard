import { useState } from 'react';

import type { Paint, Step, StepWritePayload, Tool } from '@/api/types';

export type PaintEntry = { paint: Paint; note: string };

/** Stan formularza kroku: farby (kolejność + uwagi), technika, notatka, narzędzia, „zrobione”. */
export function useStepForm(initial?: Step) {
  const [paints, setPaints] = useState<PaintEntry[]>(
    initial?.paints.map((p) => ({ paint: p.paint, note: p.note })) ?? [],
  );
  const [techniqueId, setTechniqueId] = useState<number | null>(initial?.technique?.id ?? null);
  const [note, setNote] = useState(initial?.note ?? '');
  const [tools, setTools] = useState<Tool[]>(initial?.tools ?? []);
  const [isDone, setIsDone] = useState(initial?.is_done ?? false);

  const addPaint = (paint: Paint) => setPaints((list) => [...list, { paint, note: '' }]);
  const removePaint = (index: number) => setPaints((list) => list.filter((_, i) => i !== index));
  const setPaintNote = (index: number, value: string) =>
    setPaints((list) => list.map((entry, i) => (i === index ? { ...entry, note: value } : entry)));
  const movePaint = (index: number, delta: -1 | 1) =>
    setPaints((list) => {
      const target = index + delta;
      if (target < 0 || target >= list.length) return list;
      const next = [...list];
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });

  const addTool = (tool: Tool) => setTools((list) => (list.some((t) => t.id === tool.id) ? list : [...list, tool]));
  const removeTool = (id: number) => setTools((list) => list.filter((t) => t.id !== id));

  function toPayload(): StepWritePayload {
    return {
      technique: techniqueId,
      note: note.trim(),
      paints: paints.map((entry) => ({ paint: entry.paint.id, note: entry.note.trim() })),
      tools: tools.map((tool) => tool.id),
      is_done: isDone,
    };
  }

  return {
    values: { paints, techniqueId, note, tools, isDone },
    set: { techniqueId: setTechniqueId, note: setNote, isDone: setIsDone },
    addPaint,
    removePaint,
    setPaintNote,
    movePaint,
    addTool,
    removeTool,
    toPayload,
  };
}
