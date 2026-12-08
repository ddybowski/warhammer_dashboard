const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

/** Sprawdza, czy tekst to poprawna data w formacie RRRR-MM-DD. */
export function isValidDate(value: string): boolean {
  if (!DATE_RE.test(value)) return false;
  const [y, m, d] = value.split('-').map(Number);
  const date = new Date(Date.UTC(y, m - 1, d));
  return date.getUTCFullYear() === y && date.getUTCMonth() === m - 1 && date.getUTCDate() === d;
}
