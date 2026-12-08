# API – endpointy i konwencje

Swagger: http://localhost:8001/api/docs/ · schemat OpenAPI: `/api/schema/`

## Konwencje
- JSON, autoryzacja `Authorization: Bearer <access>` (patrz [auth.md](auth.md)).
- Listy paginowane: `?page=N`, odpowiedź `{count, next, previous, results}` (20/stronę). Słowniki (systemy gier,
  frakcje, producenci, techniki) bez paginacji.
- Wyszukiwanie `?search=`, sortowanie `?ordering=pole` / `-pole`, filtry jako parametry.
- Cudzy prywatny zasób → `404`; cudzy publiczny – zapis → `403`; brak tokena → `401`.
- Upload zdjęć: `multipart/form-data`, pole `image` (+ `caption`), max 10 MB.
- Zmiana kolejności: `POST …/reorder/` z `{"ids": [3, 1, 2]}` – pełna lista ID w nowej kolejności.

## Konta – `/api/auth/`, `/api/users/` → [auth.md](auth.md)

## Katalog – `/api/catalog/` (odczyt bez logowania)
| Metoda | Ścieżka | Uwagi |
|--------|---------|-------|
| GET | `game-systems/`, `factions/?game_system=`, `manufacturers/` | słowniki |
| GET | `miniatures/?search=&game_system=&faction=&manufacturer=` | figurki |
| GET, POST | `miniature-requests/` | moje zgłoszenia figurek (auth) |
| GET | `paints/?search=&brand=&range=&type=` | farby (`brand`, `range` = ID) |
| GET | `techniques/` | techniki |
| GET, POST | `tools/?search=&category=` | katalog + moje; POST = własne narzędzie |
| PATCH, DELETE | `tools/{id}/` | tylko własne |

## Projekty – `/api/` (wymagane logowanie)
| Metoda | Ścieżka | Uwagi |
|--------|---------|-------|
| GET | `projects/?status=&visibility=&search=&ordering=` | moje projekty |
| GET | `projects/?scope=public` | publiczne projekty wszystkich |
| POST | `projects/` | `name`, `miniature` **albo** `custom_miniature_name` (+`request_catalog_addition`), `quantity`, `status`, `visibility`, `description`, `started_at`, `finished_at`, `tools` [id] |
| GET, PATCH, PUT, DELETE | `projects/{id}/` | szczegóły = pełne drzewo: zdjęcia, narzędzia, etapy → kroki → farby |
| POST | `projects/{id}/copy/` | `{name?}` – kopia jako szablon (własny lub publiczny) |
| POST | `projects/{id}/stages/` | `{name, description?}` – nowy etap na końcu |
| POST | `projects/{id}/stages/reorder/` | `{ids}` |
| POST | `projects/{id}/photos/` | multipart; pierwsze zdjęcie = okładka |
| PATCH, DELETE | `project-photos/{id}/` | `caption`, `is_cover` |
| GET, PATCH, PUT, DELETE | `stages/{id}/` | |
| POST | `stages/{id}/steps/` | `{technique?, note?, paints: [{paint, note?}], tools: [id], is_done?}` |
| POST | `stages/{id}/steps/reorder/` | `{ids}` |
| GET, PATCH, PUT, DELETE | `steps/{id}/` | `paints`/`tools` przy zapisie zastępują całą listę; `is_done` ustawia `done_at` |
| POST | `steps/{id}/photos/` | multipart |
| DELETE | `step-photos/{id}/` | |

Lista projektów zwraca `progress: {done, total}` (kroki zrobione/wszystkie) i `cover` (URL okładki).
