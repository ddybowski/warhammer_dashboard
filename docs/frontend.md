# Front mobilny (React Native / Expo)

Status: **jeszcze nie założony** (katalog `mobile/`).

## Zasady
- **Na start proste widoki** – standardowe komponenty, minimum stylowania, nacisk na działanie.
- **Wygląd do podmiany:** w przyszłości użytkownik przekaże projekty ekranów (zdjęcia / Figma) do wiernego odtworzenia.
  Dlatego:
  - logika (wywołania API, stan, walidacja) w hookach/serwisach (`src/api`, `src/hooks`), nie w komponentach ekranów;
  - ekrany składane z małych komponentów UI (`src/components`), style w jednym miejscu (motyw: kolory, typografia, odstępy);
  - przy odtwarzaniu ekranu z obrazka: zachować logikę, wymienić tylko warstwę widoku.
- Tokeny JWT w `expo-secure-store`; automatyczne odświeżanie access tokena przy 401 (patrz `auth.md`).
- Adres API z konfiguracji (`EXPO_PUBLIC_API_URL`), dla emulatora Androida `http://10.0.2.2:8001`.

## Ekrany (plan)
| Ekran | Funkcja | Status |
|-------|---------|--------|
| Logowanie / rejestracja / reset hasła | 00 | do zrobienia |
| Lista projektów, szczegóły, formularze etapu i kroku | 01 | do zrobienia |
