# Front mobilny (React Native / Expo)

Status: **v1 zbudowana** (Expo SDK 58, TypeScript, expo-router) – **do przetestowania na telefonie** (Expo Go).
Specyfikacja: [features/02-aplikacja-mobilna-v1.md](features/02-aplikacja-mobilna-v1.md). Wszystkie teksty w aplikacji są po polsku.

## Zasady
- **Na start proste widoki** – standardowe komponenty, minimum stylowania, nacisk na działanie.
- **Wygląd do podmiany:** w przyszłości użytkownik przekaże projekty ekranów (zdjęcia / Figma) do wiernego odtworzenia.
  Dlatego:
  - logika (wywołania API, stan, walidacja) w `src/api`, `src/hooks`, `src/auth` – nie w ekranach;
  - ekrany (`src/app`) są cienkie i składają małe komponenty z `src/components`;
  - kolory, odstępy, promienie i typografia w jednym miejscu: `src/theme` (jasny/ciemny wg ustawienia telefonu);
  - przy odtwarzaniu ekranu z obrazka: zachować hooki i API, wymienić tylko warstwę widoku (komponenty + theme).
- Tokeny JWT w `expo-secure-store`; przy 401 jedno odświeżenie tokena (wspólne dla równoległych zapytań, refresh jest
  rotowany – zapisujemy nową parę), potem wylogowanie (patrz [auth.md](auth.md)).
- Adres API z `EXPO_PUBLIC_API_URL` (domyślnie `http://localhost:8001`, emulator Androida `http://10.0.2.2:8001`).

## Struktura `mobile/`
```
mobile/
  app.json                 nazwa, scheme `warhammerhub`, wtyczki (expo-secure-store, expo-image-picker z polskimi opisami uprawnień)
  start-mobile.cmd         uruchomienie na Windowsie (IP, .env.local, S3_PUBLIC_URL, npm install, expo start)
  .env.example             wzór konfiguracji (EXPO_PUBLIC_API_URL)
  src/
    app/                   trasy expo-router (ekrany)
      _layout.tsx          QueryClient + AuthProvider + bramka logowania (Stack.Protected)
      (auth)/              login, register, forgot-password
      (tabs)/              index (Projekty), profile (Profil)
      reset-password.tsx   ekran nowego hasła (deep link lub ręcznie uid+token) – poza (auth), działa też po zalogowaniu
      verify-email.tsx     deep link potwierdzenia e-maila
      projects/new, projects/[id]/{index,edit,new-stage}, stages/[id]/{index,new-step}, steps/[id]
      profile-edit.tsx, change-password.tsx
    api/                   client.ts (fetch, JSON/multipart, odświeżanie tokenów), errors.ts (ApiError, polskie błędy DRF),
                           tokenStorage.ts, auth.ts, users.ts, catalog.ts, projects.ts, types.ts, schema.d.ts (generowany)
    auth/AuthProvider.tsx  user, login, register, logout, logoutAll
    hooks/                 react-query: useProjects, useStageMutations, useStepMutations, useCatalogSearch, useProfile,
                           formularze (useProjectForm, useStepForm), useImagePicker, useDebounce
    components/            Screen, Button, TextField, Card, ListItem, StatusBadge, ProgressBar, EmptyState, ErrorView,
                           LoadingView, SearchPicker, ColorDot, PhotoGallery, ReorderButtons, ConfirmDialog, Chips, ...
    theme/                 colors.ts (palety light/dark, akcent #B3261E), index.ts (useTheme, spacing, radius, typography)
    constants/labels.ts    polskie etykiety statusów, widoczności, kategorii narzędzi
```

## Typy API (OpenAPI)
`src/api/schema.d.ts` jest generowany ze Swaggera działającego API i trzymany w repozytorium:
```bash
cd mobile
npm run gen:api            # domyślnie http://localhost:8001, albo EXPO_PUBLIC_API_URL=...
```
Po zmianie serializerów w `api/` wygeneruj plik ponownie. `src/api/types.ts` poprawia miejsca, w których schemat
nie opisuje nullowalności (np. `cover`) lub własnej serializacji (kroki zwracają pełne obiekty farb i narzędzi).

## Uruchomienie na telefonie (Windows + Expo Go)
Wymagane: Node.js, Docker Desktop, aplikacja **Expo Go** w telefonie, telefon i komputer w **tej samej sieci Wi-Fi**.
1. Backend: dwuklik **`start.cmd`** w katalogu głównym (API na porcie 8001; w trybie dev tworzy konto testowe, patrz niżej).
2. Aplikacja: dwuklik **`mobile\start-mobile.cmd`**. Skrypt sam wykryje IP komputera, zapisze `mobile\.env.local`
   (`EXPO_PUBLIC_API_URL=http://<IP>:8001`), ustawi `S3_PUBLIC_URL=http://<IP>:9000/media` w głównym `.env`
   (jeśli się zmieniło – zrestartuje kontener `api`), doinstaluje zależności i uruchomi `npx expo start`.
3. Zeskanuj kod QR w Expo Go (Android) albo aparatem (iOS → Expo Go).
4. Zaloguj się kontem testowym **`tester@example.com` / `Malowanie123!`** (tworzy je `seed_dev`; na ekranie logowania w trybie dev jest podpowiedź).
   Konto ma przykładowy projekt „Skaven Clanrat”.

### Rozwiązywanie problemów
- **Telefon nie łączy się z API / „Brak połączenia z serwerem”** – ta sama sieć Wi-Fi (nie „gościnna” z izolacją klientów),
  w `mobile\.env.local` poprawny IP, API działa (`http://<IP>:8001/api/health/` otwiera się w przeglądarce telefonu).
- **Zapora Windows** – przy pierwszym uruchomieniu zapyta o Node.js: zezwól na **sieciach prywatnych**. Jeśli nie pytała,
  dodaj regułę przychodzącą dla portów 8081 (Metro), 8001 (API) i 9000 (zdjęcia). Sieć Wi-Fi ustaw jako „prywatna”.
- **Zdjęcia się nie wyświetlają** – adres zdjęć to `S3_PUBLIC_URL` z `.env` (musi być `http://<IP>:9000/media`, nie `localhost`).
  `start-mobile.cmd` ustawia go automatycznie; po ręcznej zmianie zrestartuj API: `docker compose up -d api`.
  Po zmianie IP (np. inna sieć) uruchom `start-mobile.cmd` ponownie – zdjęcia zapisane wcześniej z innym adresem nie zmienią URL.
- **Zmiana `.env.local` nie działa** – zrestartuj Expo (`Ctrl+C` i ponownie `start-mobile.cmd`; w razie potrzeby `npx expo start -c`).
- **Maile (reset hasła, weryfikacja)** – w dev lądują w Mailpicie `http://localhost:8025`. Linki `warhammerhub://…`
  otwórz na telefonie; w Expo Go schemat to `exp://…`, więc w Expo Go wpisz `uid` i `token` z linku ręcznie na ekranie „Nowe hasło”.

## Ekrany
| Ekran | Trasa | Status |
|-------|-------|--------|
| Logowanie, rejestracja, „Nie pamiętam hasła” | `(auth)/login`, `register`, `forgot-password` | gotowe (do testu na telefonie) |
| Nowe hasło (uid + token), weryfikacja e-maila | `reset-password`, `verify-email` | gotowe |
| Lista projektów (filtr statusu, odświeżanie, doczytywanie, „+”) | `(tabs)/index` | gotowe |
| Nowy / edycja projektu | `projects/new`, `projects/[id]/edit` | gotowe |
| Szczegóły projektu (galeria, etapy, kroki ↑↓, „zrobione”, kopiuj, usuń) | `projects/[id]` | gotowe |
| Etap: nowy / edycja | `projects/[id]/new-stage`, `stages/[id]` | gotowe |
| Krok: nowy / edycja (farby, technika, narzędzia, zdjęcia) | `stages/[id]/new-step`, `steps/[id]` | gotowe |
| Profil, edycja profilu, zmiana hasła, wylogowanie | `(tabs)/profile`, `profile-edit`, `change-password` | gotowe |
