# Warhammer Painting Hub

Aplikacja mobilna + API dla hobbystów malujących figurki.

## Funkcje (plan)
- **Plany malowania** – schematy krok po kroku dla modeli (farby, techniki, kolejność warstw)
- **Kolekcja modeli** – katalog posiadanych figurek i ich status (kupione / złożone / pomalowane)
- **Poradniki** – tworzenie i publikowanie tutoriali
- **Społeczność** – miejsce wymiany prac, komentarzy i inspiracji
- **Farby i narzędzia** – inwentarz posiadanych farb, pędzli i akcesoriów

## Struktura repozytorium
| Folder    | Zawartość                                   |
|-----------|---------------------------------------------|
| `mobile/` | Aplikacja mobilna                           |
| `api/`    | Backend / REST API                          |
| `shared/` | Wspólne modele danych, kontrakty API        |
| `docs/`   | Dokumentacja, decyzje architektoniczne      |
| `design/` | Makiety, assety graficzne                   |

## Uruchomienie środowiska deweloperskiego

Wymagany jest tylko Docker Desktop.

```bash
cp .env.example .env        # opcjonalnie – wszystko ma wartości domyślne
docker compose up -d --build
docker compose logs -f api  # podgląd logów API
```

Na Windows wystarczy dwuklik na **`start.cmd`**: uruchomi Docker Desktop (jeśli trzeba), zbuduje kontenery,
poczeka na API i otworzy Swaggera. **`stop.cmd`** zatrzymuje środowisko.

Przy starcie API samo wykonuje migracje i tworzy konto admina (`admin@example.com` / `admin`).
Logowanie i konta (JWT) opisuje [docs/auth.md](docs/auth.md). Cała dokumentacja: [docs/README.md](docs/README.md).
Kod w `api/` jest podmontowany do kontenera, więc zmiany przeładowują się od razu.

| Usługa              | Adres                               | Dane logowania          |
|---------------------|-------------------------------------|-------------------------|
| API                 | http://localhost:8001/api/          |                         |
| Swagger (docs)      | http://localhost:8001/api/docs/     |                         |
| Panel admina Django | http://localhost:8001/admin/        | admin@example.com / admin |
| Adminer (baza)      | http://localhost:8081               | warhammer / warhammer, baza `warhammer` |
| MinIO (zdjęcia)     | http://localhost:9001               | minio / minio12345      |
| Mailpit (maile)     | http://localhost:8025               |                         |
| PostgreSQL          | localhost:5434                      | warhammer / warhammer   |

Przydatne komendy:

```bash
docker compose exec api python manage.py startapp nazwa apps/nazwa   # nowa aplikacja
docker compose exec api python manage.py makemigrations
docker compose exec api python manage.py shell_plus                  # shell z auto-importem modeli
docker compose exec api pytest
docker compose exec api python manage.py import_paints /docs/samples/paints_sample.csv   # przykładowe farby
docker compose exec api ruff check . --fix
docker compose down -v                                               # reset bazy i plików
```

Debugowanie: ustaw `DEBUGPY=1` w `.env`, zrestartuj `api` i podłącz debugger (VS Code / PyCharm)
na `localhost:5678` (mapowanie ścieżek: `./api` → `/app`).

Logowanie z aplikacji mobilnej: `POST /api/auth/token/` (JWT), odświeżanie `POST /api/auth/token/refresh/`.

## Aplikacja mobilna
Aplikacja w React Native (Expo, SDK 58) leży w `mobile/`. Test na telefonie z **Expo Go** (telefon i komputer w tej samej sieci Wi-Fi):
1. uruchom backend: `start.cmd`,
2. uruchom aplikację: `mobile\start-mobile.cmd` (sam ustawi adres API i adres zdjęć, doinstaluje zależności i pokaże kod QR),
3. zeskanuj kod QR w Expo Go i zaloguj się kontem testowym `tester@example.com` / `Malowanie123!` (tworzy je komenda `seed_dev` przy starcie API w trybie dev).

Szczegóły i rozwiązywanie problemów (zapora, Wi-Fi, adres zdjęć): [docs/frontend.md](docs/frontend.md).

