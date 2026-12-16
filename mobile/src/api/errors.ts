export type ApiErrorKind = 'network' | 'timeout' | 'http';

const STATUS_MESSAGES: Record<number, string> = {
  400: 'Nieprawidłowe dane.',
  401: 'Sesja wygasła. Zaloguj się ponownie.',
  403: 'Brak uprawnień do tej operacji.',
  404: 'Nie znaleziono zasobu.',
  413: 'Plik jest za duży.',
  429: 'Zbyt wiele prób. Spróbuj ponownie za chwilę.',
};

function flatten(value: unknown): string[] {
  if (value == null) return [];
  if (typeof value === 'string') return [value];
  if (Array.isArray(value)) return value.flatMap(flatten);
  if (typeof value === 'object') {
    return Object.entries(value as Record<string, unknown>).flatMap(([key, v]) =>
      flatten(v).map((msg) => (/^\d+$/.test(key) ? msg : `${key}: ${msg}`)),
    );
  }
  return [String(value)];
}

/** Błąd API z polskim komunikatem i błędami pól wyciągniętymi z odpowiedzi DRF. */
export class ApiError extends Error {
  readonly status: number;
  readonly kind: ApiErrorKind;
  /** Błędy pól (`{ name: "To pole jest wymagane." }`). */
  readonly fieldErrors: Record<string, string>;
  /** Błędy ogólne (`detail`, `non_field_errors`). */
  readonly generalErrors: string[];

  constructor(
    message: string,
    options: {
      status?: number;
      kind?: ApiErrorKind;
      fieldErrors?: Record<string, string>;
      generalErrors?: string[];
    } = {},
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = options.status ?? 0;
    this.kind = options.kind ?? 'http';
    this.fieldErrors = options.fieldErrors ?? {};
    this.generalErrors = options.generalErrors ?? [];
  }

  /** Komunikat do banera nad formularzem: błędy ogólne + błędy pól, których formularz nie pokazuje. */
  formMessage(shownFields: string[] = []): string {
    const rest = Object.entries(this.fieldErrors)
      .filter(([field]) => !shownFields.includes(field))
      .map(([field, msg]) => `${field}: ${msg}`);
    const all = [...this.generalErrors, ...rest];
    if (all.length > 0) return all.join('\n');
    return Object.keys(this.fieldErrors).length > 0 ? '' : this.message;
  }
}

export function networkError(): ApiError {
  return new ApiError('Brak połączenia z serwerem. Sprawdź internet i adres API.', { kind: 'network' });
}

export function timeoutError(): ApiError {
  return new ApiError('Serwer nie odpowiada. Spróbuj ponownie.', { kind: 'timeout' });
}

/** Buduje ApiError z treści odpowiedzi DRF (pola, `detail`, `non_field_errors`, lista). */
export function parseApiError(status: number, data: unknown): ApiError {
  const fieldErrors: Record<string, string> = {};
  const generalErrors: string[] = [];

  if (data && typeof data === 'object' && !Array.isArray(data)) {
    for (const [key, value] of Object.entries(data as Record<string, unknown>)) {
      const messages = flatten(value);
      if (messages.length === 0) continue;
      if (key === 'detail' || key === 'non_field_errors') generalErrors.push(...messages);
      else fieldErrors[key] = messages.join(' ');
    }
  } else if (Array.isArray(data) || typeof data === 'string') {
    generalErrors.push(...flatten(data));
  }

  if (status === 429) generalErrors.splice(0, generalErrors.length, STATUS_MESSAGES[429]);

  const message =
    generalErrors.join('\n') ||
    Object.entries(fieldErrors)
      .map(([field, msg]) => `${field}: ${msg}`)
      .join('\n') ||
    STATUS_MESSAGES[status] ||
    (status >= 500 ? 'Błąd serwera. Spróbuj ponownie później.' : 'Wystąpił błąd.');

  return new ApiError(message, { status, fieldErrors, generalErrors });
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return 'Wystąpił nieoczekiwany błąd.';
}

/** Zamienia dowolny błąd z mutacji na ApiError (albo null, gdy nie było błędu). */
export function toApiError(error: unknown): ApiError | null {
  if (!error) return null;
  return error instanceof ApiError ? error : new ApiError(errorMessage(error));
}
