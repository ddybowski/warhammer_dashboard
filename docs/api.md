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
| GET | `miniature-kinds/` | typy figurek (bez paginacji) |
| GET, POST | `miniatures/?search=&game_system=&faction=&manufacturer=&kind=&source=catalog\|mine` | katalog + moje własne (`kind`, `is_custom`); POST (auth) = własna figurka: `name`, `kind?`, `game_system?`, `faction?`, `manufacturer?`, `image?` |
| GET, PATCH, DELETE | `miniatures/{id}/` | zmiana/usunięcie tylko własnych (katalog → 403; użyta w projekcie/na półce → 400 przy DELETE) |
| GET, POST | `miniature-requests/` | moje zgłoszenia figurek (auth) |
| GET | `paints/?search=&brand=&range=&type=` | farby (`brand`, `range` = ID); pole `shelf_status` (null bez logowania / poza półką); `type` w tym `varnish` |
| GET | `techniques/` | techniki |
| GET, POST | `tools/?search=&category=` | katalog + moje; POST = własne narzędzie |
| PATCH, DELETE | `tools/{id}/` | tylko własne |

## Półka – `/api/shelf/` (wymagane logowanie; cudzy wpis → 404)
| Metoda | Ścieżka | Uwagi |
|--------|---------|-------|
| GET | `paints/?status=owned,low&brand=&type=&search=` | farby na półce: `{paint, status, updated_at}` (paginacja) |
| PUT | `paints/{paint_id}/` | `{status}`; upsert po ID farby: 201 (nowy) / 200 (zmiana); 404 gdy farba nie istnieje/nieaktywna |
| DELETE | `paints/{paint_id}/` | „Nie mam”: 204; 404 gdy nie ma na półce |
| GET | `shopping-list/` | farby `low` + `wanted` (te same filtry); 403 bez uprawnienia `shopping_list` |
| GET | `summary/` | `{paints: {owned, low, wanted}, tools: n, miniatures: {unpainted, primed, in_progress, painted, total}}` (figurki = sumy ilości) |
| GET, POST | `tools/?category=&search=` | `{tool, quantity, note}`; narzędzie z katalogu lub własne; duplikat → 400; odpowiedź z zagnieżdżonym narzędziem |
| GET, PATCH, DELETE | `tools/{id}/` | PATCH: tylko `quantity`, `note` |
| GET, POST | `miniatures/?status=&kind=&search=` | `{miniature, quantity, status, note}`; figurka z katalogu lub własna; odpowiedź z zagnieżdżoną figurką (`id, name, image, kind, is_custom`) |
| GET, PATCH, DELETE | `miniatures/{id}/` | |

## Projekty – `/api/` (wymagane logowanie)
| Metoda | Ścieżka | Uwagi |
|--------|---------|-------|
| GET | `projects/?status=&visibility=&search=&ordering=` | moje projekty |
| GET | `projects/?scope=public` | publiczne projekty wszystkich |
| POST | `projects/` | `name`, `miniature` (z katalogu lub własna figurka; cudza prywatna → 400) **albo** `custom_miniature_name` (+`request_catalog_addition`), `quantity` (tworzy figurki „Figurka 1…N”, domyślnie 1) lub `figures: [{name}]` (wtedy `quantity` = ich liczba), `status`, `visibility`, `description`, `started_at`, `finished_at`, `tools` [id] |
| GET, PATCH, PUT, DELETE | `projects/{id}/` | szczegóły = pełne drzewo: zdjęcia, narzędzia, figurki (`figures`), etapy → kroki → farby; `figures_progress {painted, total}` także na liście. PATCH `quantity` dokłada figurki „Figurka N” albo usuwa ostatnie |
| POST | `projects/{id}/copy/` | `{name?}` – kopia jako szablon (własny lub publiczny); kopiuje figurki (nazwy, kolejność) i tytuły kroków, bez zdjęć, nadpisań i odhaczeń |
| POST | `projects/{id}/stages/` | `{name, description?}` – nowy etap na końcu |
| POST | `projects/{id}/stages/reorder/` | `{ids}` |
| POST | `projects/{id}/photos/` | multipart; pierwsze zdjęcie = okładka |
| GET, POST | `projects/{id}/figures/` | GET: figurki projektu (jak widoczność projektu); POST (właściciel): `{name?, photo?, is_painted_override?}` (multipart dla zdjęcia), domyślnie „Figurka N”; aktualizuje `quantity` i cofa „zrobione” kroków |
| POST | `projects/{id}/figures/reorder/` | `{ids}` – wszystkie ID w nowej kolejności |
| PATCH, DELETE | `project-figures/{id}/` | PATCH: `name`, `photo` (multipart), `is_painted_override` (null = auto). DELETE: ostatniej figurki nie da się usunąć (400 „Projekt musi mieć co najmniej jedną figurkę.”) |
| PATCH, DELETE | `project-photos/{id}/` | `caption`, `is_cover` |
| GET, PATCH, PUT, DELETE | `stages/{id}/` | |
| POST | `stages/{id}/steps/` | `{title?, technique?, note?, paints: [{paint, note?}], tools: [id], is_done?}` |
| POST | `stages/{id}/steps/reorder/` | `{ids}` |
| GET, PATCH, PUT, DELETE | `steps/{id}/` | `paints`/`tools` przy zapisie zastępują całą listę; `is_done` jest wyliczane z `done_figures` (tylko odczyt w praktyce); zgodność: zapis `is_done: true` odhacza wszystkie figurki, `false` czyści |
| PUT | `steps/{id}/figures-done/` | `{figure_ids}` – ustawia dokładnie figurki z odhaczonym krokiem (ID spoza projektu → 400); zwraca krok (`done_figures`, `is_done`, `done_at`) |
| POST | `steps/{id}/photos/` | multipart |
| DELETE | `step-photos/{id}/` | |

Lista projektów zwraca `progress: {done, total}` (kroki zrobione/wszystkie) i `cover` (URL okładki).
