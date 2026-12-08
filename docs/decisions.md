# Dziennik decyzji

Format: data – decyzja – powód / źródło.

## 2026-12-08
- **Stack API: Django + DRF + PostgreSQL** – zgodnie z wcześniejszym projektem właściciela (miniatures-hub).
- **Logowanie e-mailem, `username` = publiczny nick** – wygodne dla mobile, nick potrzebny w społeczności.
- **JWT: access 15 min, refresh 30 dni z rotacją i blacklistą** – bezpieczeństwo przy długich sesjach mobilnych.
- **MinIO → `pgsty/minio`, bucket tworzy API (`ensure_bucket`)** – oficjalne obrazy `minio/minio` i `minio/mc` usunięte z Docker Huba (09.2026).
- **Proces: wywiad przed każdą funkcją + dokumentacja w `docs/`** – prośba właściciela.
- **Podział: Opus planuje, Sonnet implementuje** – prośba właściciela.
- **Front: React Native (Expo), na start proste widoki**; później odtwarzanie ekranów ze zdjęć/Figmy.
- **CI: GitHub Actions sprawdza migracje przy każdym PR** (brakujące/konfliktowe migracje, migracje od zera, aktualizacja z gałęzi bazowej, wycofanie i ponowne zastosowanie, lint niekompatybilności) – migracje muszą być odwracalne i bezpieczne dla wdrożeń bez przestoju; szczegóły: [ci.md](ci.md).

### Wywiad: projekty malowania (funkcja 01)
- Katalog figurek uzupełnia **tylko admin**. Dane figurki: system gry, frakcja, zdjęcie, producent.
- Brak figurki w katalogu → użytkownik **wpisuje własną nazwę** i może **zgłosić ją adminowi**; po akceptacji projekty są podpinane pod figurkę z katalogu.
- Farby wybierane **wyłącznie ze wspólnego katalogu**; katalog startowy importuje właściciel z pliku CSV (komenda `import_paints`).
- Techniki: **lista edytowalna przez admina** (startowo 15 technik).
- Narzędzia: **katalog admina + własne wpisy użytkownika**; przypisywane **do projektu i do kroku**.
- Struktura: **Projekt → Etapy → Kroki**; krok = kilka farb (z kolejnością i uwagą, np. „1:1”), technika, notatka, zdjęcia, narzędzia.
- Projekt: nazwa, figurka, **liczba sztuk**, status (**planowany / w trakcie / wstrzymany / ukończony**), opis, zdjęcia (z okładką), daty startu/końca, widoczność (**prywatny/publiczny – wybór użytkownika**).
- Kolejność etapów i kroków **zmienialna**, kroki **odhaczane** (postęp), projekt można **skopiować jako szablon**.

### Aplikacja mobilna v1 (funkcja 02)
- **Expo SDK 58 + TypeScript + expo-router**, dane: `@tanstack/react-query`, tokeny w `expo-secure-store`; testy na telefonie przez Expo Go.
- **Typy z OpenAPI** (`openapi-typescript`, `npm run gen:api`, plik `src/api/schema.d.ts` w repozytorium); `overrides` w `package.json`, bo Expo SDK 58 używa TypeScript 6, a `openapi-typescript` deklaruje TS 5.
- **Bramka logowania: `Stack.Protected`** w głównym layoucie; `reset-password` i `verify-email` leżą poza grupą `(auth)`, żeby deep linki działały także po zalogowaniu.
- **Odświeżanie tokena: jedna wspólna obietnica** dla równoległych 401; refresh jest rotowany, więc zapisujemy nową parę; po nieudanym odświeżeniu wylogowanie (błąd sieci nie wylogowuje).
- **Dane deweloperskie: komenda `seed_dev`** (konto `tester@example.com` / `Malowanie123!`, figurki, narzędzia, farby z CSV, przykładowy projekt) uruchamiana przy starcie API tylko gdy `DJANGO_DEBUG=true`.
- **Zdjęcia na telefonie:** `S3_PUBLIC_URL` musi wskazywać IP komputera (`start-mobile.cmd` ustawia je automatycznie).

