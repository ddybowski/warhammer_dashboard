# Architektura

```
[Aplikacja mobilna (Expo)] --HTTPS/JSON + JWT--> [API Django/DRF] --> [PostgreSQL]
                                                        |
                                                        +--> [MinIO / S3] (zdjęcia: figurki, projekty, kroki, awatary)
                                                        +--> [SMTP] (Mailpit w dev: weryfikacja e-maila, reset hasła)
```

## Usługi docker compose (dev)
| Usługa | Port | Rola |
|--------|------|------|
| api | 8001 | Django (runserver z hot reload, migracje + admin + bucket przy starcie) |
| db | 5434 | PostgreSQL 17 |
| minio | 9000 / 9001 | magazyn plików S3 (`pgsty/minio` – oficjalne obrazy MinIO wycofane 09.2026) |
| adminer | 8081 | podgląd bazy |
| mailpit | 8025 | przechwytywanie maili |

## Start kontenera api (`api/docker/entrypoint.sh`)
1. `migrate` 2. `ensure_bucket` (tworzy bucket `media` z publicznym odczytem) 3. konto admina z env
4. `runserver` (DEBUG) / `gunicorn` (prod). `DEBUGPY=1` → debugger na porcie 5678.

## Pliki / zdjęcia
- Zapis przez `django-storages` (S3) gdy ustawione `S3_ENDPOINT_URL`, inaczej lokalnie `media/`.
- Publiczny adres plików: `S3_PUBLIC_URL` (dla emulatora Androida `http://10.0.2.2:9000/media`).
- Limit zdjęcia: 10 MB.

## Uprawnienia – ogólna zasada
- Katalogi (figurki, farby, techniki): odczyt dla wszystkich, zapis tylko admin (panel Django).
- Dane użytkownika (projekty, własne narzędzia): pełny dostęp tylko właściciel.
- Cudzy zasób prywatny → **404** (nie zdradzamy istnienia); cudzy publiczny → tylko odczyt (zapis → 403).
