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

## 2026-12-16 – przegląd stanu projektu
- **Produkcja (`DJANGO_DEBUG=false`):** API nie wystartuje z domyślnym kluczem deweloperskim (`ImproperlyConfigured`);
  bezpieczne ciasteczka, `SECURE_PROXY_SSL_HEADER` (API za reverse proxy z HTTPS), przekierowanie na HTTPS
  (`DJANGO_SECURE_SSL_REDIRECT`, healthcheck `/api/health/` wyłączony z przekierowania), HSTS przez `DJANGO_SECURE_HSTS_SECONDS`
  (domyślnie 0 – włączać świadomie, bo trudno wycofać).
- **Kod API sformatowany `ruff format`** (wcześniej 9 plików odbiegało od formatu).

## 2026-12-16 – duplikaty farb (funkcja 03)
- Tożsamość farby zostaje `(range, name)`; kod producenta/EAN to **alias** w osobnej tabeli `PaintCode`, nie pole `Paint.code`
  (makieta „Model danych Pracowni" przewidywała jedno pole – zastępujemy je tabelą).
- Farby dodaje się przez **zgłoszenie + moderację** (jak `MiniatureRequest`), z podpowiedzią duplikatów.
- Jedna farba, wiele kodów/nazw (`PaintCode`, `PaintAlias`); farby różnych marek nie są scalane, najwyżej „odpowiedniki" (później).
- Scalanie duplikatów przez admina z `merged_into`. Szczegóły: [features/03-duplikaty-farb.md](features/03-duplikaty-farb.md).

## 2026-12-16 – półka (funkcja 04, etap 1 prototypu „Pracownia”)
- **Zakres etapu 1:** półka (farby, narzędzia, figurki), typy figurek, własne figurki, figurki w projekcie. Poradniki,
  społeczność, modele 3D i sprzedaż – kolejne etapy, każdy z osobnym wywiadem.
- **Etapy projektu zostają**, krok dostaje nazwę (`title`); **odhaczanie kroku osobno na każdej figurce** (`ProjectFigure`,
  `Step.done_figures`). `Step.is_done` zostaje w bazie, ale jest wyliczane (zrobione = na wszystkich figurkach);
  `PATCH is_done` odhacza/czyści wszystkie figurki – zgodność z aplikacją mobilną v1.
- **`Project.quantity` zostaje** i jest zsynchronizowane z liczbą figurek (nie usuwamy kolumny – zasady migracji z [ci.md](ci.md)).
- **Figurka gotowa** = wyliczona z odhaczeń, z ręcznym nadpisaniem (`is_painted_override`).
- **Katalog figurek oficjalnych uzupełnia admin; własne figurki** (druk 3D, planszówki) dodaje użytkownik i widzi je tylko on
  (`Miniature.owner`, wzorzec `visible_to` jak w narzędziach). Zgłoszenia do katalogu zostają.
- **Podkłady i lakiery to farby** (`Paint.type`, nowy typ `varnish`); bez pola `Paint.code` – kody zgodnie z funkcją 03.
- **Farba na półce ma status** Mam / Kończy się / Potrzebuję (`owned`/`low`/`wanted`); lista zakupów = `low` + `wanted`.
- **Narzędzia i figurki na półce mają ilość i notatkę**; figurki mają 4 statusy (`unpainted`, `primed`, `in_progress`, `painted`).
- **Typy figurek (`MiniatureKind`) to słownik admina.**
- **Funkcje płatne przez flagi** (`apps/core/entitlements.py`, `has_feature`): lista zakupów jest za flagą `shopping_list`,
  na razie dostępna dla wszystkich – plan Pro włączymy bez zmiany endpointów.
