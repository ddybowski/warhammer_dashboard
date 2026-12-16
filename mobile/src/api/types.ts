import type { components } from './schema';

type S = components['schemas'];

// Typy generowane z OpenAPI (`npm run gen:api`) + poprawki tam, gdzie schemat nie opisuje
// nullowalności lub własnej serializacji (np. kroki zwracają pełne obiekty farb/narzędzi).

export type ProjectStatus = S['ProjectStatusEnum'];
export type Visibility = S['VisibilityEnum'];
export type Category = S['CategoryEnum'];
export type PaintType = S['TypeEnum'];

export type Tokens = S['Tokens'];
export type User = S['User'];
export type AuthResponse = S['AuthResponse'];

export type Paged<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type MiniatureShort = Omit<S['MiniatureShort'], 'image'> & { image: string | null };
export type Miniature = S['Miniature'];
export type Paint = S['Paint'];
export type Technique = S['Technique'];
export type Tool = S['Tool'];
export type Progress = S['Progress'];

export type StepPaint = { paint: Paint; note: string };
export type StepPhoto = S['StepPhoto'];
export type ProjectPhoto = S['ProjectPhoto'];

export type Step = Omit<S['Step'], 'technique'> & {
  technique: Technique | null;
  paints: StepPaint[];
  tools: Tool[];
};

export type Stage = Omit<S['Stage'], 'steps'> & { steps: Step[] };

type Nullable<T, K extends keyof T> = Omit<T, K> & { [P in K]: T[P] | null };

export type ProjectListItem = Nullable<S['ProjectList'], 'cover' | 'miniature'>;

export type ProjectDetail = Omit<
  Nullable<S['ProjectDetail'], 'cover' | 'miniature' | 'miniature_request'>,
  'stages'
> & { stages: Stage[] };

// --- Payloady zapisu ---

export type RegisterPayload = S['RegisterRequest'];
export type LoginPayload = S['LoginRequest'];
export type ChangePasswordPayload = S['ChangePasswordRequest'];
export type PasswordResetConfirmPayload = S['PasswordResetConfirmRequest'];
export type EmailVerifyPayload = S['EmailVerifyRequest'];
export type ProfilePatch = Pick<S['PatchedUserRequest'], 'username' | 'display_name' | 'bio'>;

export type ProjectWritePayload = Partial<
  Omit<S['ProjectWriteRequest'], 'miniature' | 'status' | 'visibility'> & {
    miniature: number | null;
    status: ProjectStatus;
    visibility: Visibility;
  }
>;

export type StepWritePayload = {
  technique?: number | null;
  note?: string;
  paints?: { paint: number; note?: string }[];
  tools?: number[];
  is_done?: boolean;
};

export type StageWritePayload = { name?: string; description?: string };

export type ToolCreatePayload = S['ToolRequest'];

export type PickedImage = {
  uri: string;
  name: string;
  type: string;
};
