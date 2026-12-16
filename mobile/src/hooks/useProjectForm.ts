import { useState } from 'react';

import type { ProjectDetail, ProjectStatus, ProjectWritePayload, Visibility } from '@/api/types';
import { isValidDate } from '@/utils/dates';

export type MiniatureChoice = { id: number; name: string };

export type ProjectFormErrors = Partial<
  Record<
    'name' | 'miniature' | 'custom_miniature_name' | 'quantity' | 'started_at' | 'finished_at' | 'description',
    string
  >
>;

/** Stan i walidacja formularza projektu (nowy / edycja). */
export function useProjectForm(initial?: ProjectDetail) {
  const initialCustom = !!initial && !initial.miniature && !!initial.custom_miniature_name;

  const [name, setName] = useState(initial?.name ?? '');
  const [miniature, setMiniature] = useState<MiniatureChoice | null>(
    initial?.miniature ? { id: initial.miniature.id, name: initial.miniature.name } : null,
  );
  const [useCustom, setUseCustom] = useState(initialCustom);
  const [customName, setCustomName] = useState(initial?.custom_miniature_name ?? '');
  const [requestCatalog, setRequestCatalog] = useState(!!initial?.miniature_request);
  const [quantity, setQuantity] = useState(String(initial?.quantity ?? 1));
  const [status, setStatus] = useState<ProjectStatus>(initial?.status ?? 'planned');
  const [visibility, setVisibility] = useState<Visibility>(initial?.visibility ?? 'private');
  const [description, setDescription] = useState(initial?.description ?? '');
  const [startedAt, setStartedAt] = useState(initial?.started_at ?? '');
  const [finishedAt, setFinishedAt] = useState(initial?.finished_at ?? '');

  function validate(): ProjectFormErrors {
    const errors: ProjectFormErrors = {};
    if (!name.trim()) errors.name = 'Podaj nazwę projektu.';
    if (useCustom) {
      if (!customName.trim()) errors.custom_miniature_name = 'Wpisz nazwę figurki.';
    } else if (!miniature) {
      errors.miniature = 'Wybierz figurkę z katalogu albo wpisz własną nazwę.';
    }
    const qty = Number(quantity);
    if (!/^\d+$/.test(quantity.trim()) || qty < 1 || qty > 999) errors.quantity = 'Liczba sztuk: od 1 do 999.';
    if (startedAt.trim() && !isValidDate(startedAt.trim())) errors.started_at = 'Użyj formatu RRRR-MM-DD.';
    if (finishedAt.trim() && !isValidDate(finishedAt.trim())) errors.finished_at = 'Użyj formatu RRRR-MM-DD.';
    if (!errors.started_at && !errors.finished_at && startedAt.trim() && finishedAt.trim() && finishedAt < startedAt) {
      errors.finished_at = 'Data zakończenia nie może być wcześniejsza niż rozpoczęcia.';
    }
    return errors;
  }

  function toPayload(): ProjectWritePayload {
    const payload: ProjectWritePayload = {
      name: name.trim(),
      quantity: Number(quantity),
      status,
      visibility,
      description: description.trim(),
      started_at: startedAt.trim() || null,
      finished_at: finishedAt.trim() || null,
    };
    if (useCustom) {
      payload.miniature = null;
      payload.custom_miniature_name = customName.trim();
      if (requestCatalog) payload.request_catalog_addition = true;
    } else {
      payload.miniature = miniature?.id ?? null;
      payload.custom_miniature_name = '';
    }
    return payload;
  }

  return {
    values: { name, miniature, useCustom, customName, requestCatalog, quantity, status, visibility, description, startedAt, finishedAt },
    set: {
      name: setName,
      miniature: setMiniature,
      useCustom: setUseCustom,
      customName: setCustomName,
      requestCatalog: setRequestCatalog,
      quantity: setQuantity,
      status: setStatus,
      visibility: setVisibility,
      description: setDescription,
      startedAt: setStartedAt,
      finishedAt: setFinishedAt,
    },
    validate,
    toPayload,
  };
}
