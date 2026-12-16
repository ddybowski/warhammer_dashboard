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

## 2026-12-16 – przegląd stanu projektu
- **Produkcja (`DJANGO_DEBUG=false`):** API nie wystartuje z domyślnym kluczem deweloperskim (`ImproperlyConfigured`);
  bezpieczne ciasteczka, `SECURE_PROXY_SSL_HEADER` (API za reverse proxy z HTTPS), przekierowanie na HTTPS
  (`DJANGO_SECURE_SSL_REDIRECT`, healthcheck `/api/health/` wyłączony z przekierowania), HSTS przez `DJANGO_SECURE_HSTS_SECONDS`
  (domyślnie 0 – włączać świadomie, bo trudno wycofać).
- **Kod API sformatowany `ruff format`** (wcześniej 9 plików odbiegało od formatu).
