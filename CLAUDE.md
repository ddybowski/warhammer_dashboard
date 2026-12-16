# Warhammer Painting Hub – kontekst dla Claude

Aplikacja mobilna + API dla hobbystów malujących figurki: plany malowania, kolekcja modeli,
poradniki, społeczność, kolekcja farb i narzędzi.

**Zacznij od przeczytania [docs/README.md](docs/README.md)** – tam jest mapa dokumentacji.

## Zasady pracy (ustalone z właścicielem projektu)
1. **Wywiad przed każdą funkcją.** Zanim zaczniesz implementować nową funkcjonalność, przeprowadź
   z użytkownikiem wywiad, jak dokładnie ma działać (pytania z opcjami, kilka rund). Nie zgaduj
   zachowania – pytaj. Wynik wywiadu zapisz jako specyfikację w `docs/features/NN-nazwa.md`.
2. **Dokumentacja jest źródłem kontekstu.** Po każdej zmianie aktualizuj: specyfikację funkcji,
   `docs/domain.md` (model danych), `docs/api.md` (endpointy), `docs/decisions.md` (decyzje).
   Dokumentacja ma pozwolić szybko złapać kontekst w nowej sesji bez czytania całego kodu.
3. **Podział ról:** Opus planuje (wywiad, specyfikacja, plan, przegląd), Sonnet implementuje
   według planu; Opus weryfikuje wynik (testy, lint, schemat API).
4. **Front na razie prosty.** Ekrany mobilne mają być proste i funkcjonalne. W przyszłości
   użytkownik będzie przekazywał projekty ekranów (zdjęcia / Figma) – wtedy odtwarzaj je wiernie.
   Dlatego trzymaj logikę poza komponentami widoku (osobne hooki/serwisy API), żeby wygląd
   dało się podmienić bez ruszania logiki.
5. Teksty dla użytkownika (komunikaty błędów, verbose_name, opisy w Swaggerze) – **po polsku**.
   Kod, nazwy zmiennych i commitów technicznych – angielski/polski wg istniejącego stylu.

## Stack
- **API:** Django 5.2 + DRF, JWT (simplejwt, rotacja + blacklist), drf-spectacular (Swagger),
  PostgreSQL 17, pliki w S3 (MinIO – obraz `pgsty/minio`), maile przez Mailpit w dev.
- **Mobile:** React Native (Expo) – katalog `mobile/` (jeszcze nie założony).
- **Dev:** `docker compose up -d --build` albo `start.cmd` (Windows). Szczegóły: README.md.

## Komendy
```bash
docker compose exec api pytest                 # testy
docker compose exec api ruff check . --fix     # lint
docker compose exec api python manage.py makemigrations
scripts/check_migrations.sh main               # walidacja migracji jak w CI (lokalnie, z kat. głównego; zob. docs/ci.md)
docker compose exec api python manage.py import_paints /docs/samples/paints_sample.csv
```

## Struktura API (`api/`)
- `config/` – ustawienia, główne URL-e
- `apps/core` – health check, komendy `ensure_bucket` i `seed_dev` (konto testowe + dane przykładowe, tylko dev), flagi funkcji (`entitlements.py`)
- `apps/accounts` – użytkownik (logowanie e-mailem), JWT, profil
- `apps/catalog` – katalogi: figurki, systemy gier, frakcje, producenci, farby, techniki, narzędzia, zgłoszenia figurek
- `apps/projects` – projekty malowania: figurki projektu, etapy, kroki (odhaczane na figurkach), farby w krokach, zdjęcia, kopiowanie
- `apps/shelf` – półka użytkownika: farby (mam / kończy się / potrzebuję, lista zakupów), narzędzia, figurki; flagi funkcji płatnych w `apps/core/entitlements.py`
