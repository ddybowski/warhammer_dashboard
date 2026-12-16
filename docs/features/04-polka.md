# 04 – Półka (etap 1 nowego prototypu)

Status: **API – gotowe** (2026-12-16) · Mobile, QA – nie rozpoczęte. Źródło: wywiad z 2026-12-16, prototyp „Pracownia” (projekt bazy i przegląd: strony
„Model danych Pracowni” i „Przegląd modelu danych”).

## Cel
Użytkownik prowadzi „półkę”: farby, które ma, które się kończą i które musi kupić, swoje narzędzia
i figurki. To fundament pod poradniki („masz 5/7 farb”, „prawie masz wszystko”) i listę zakupów.
W tym etapie projekty dostają też figurki z nazwami i odhaczanie kroków na każdej figurce.

## Decyzje z wywiadu
1. Zakres: tylko etap 1 (półka, typy figurek, własne figurki, figurki w projekcie). Poradniki, społeczność,
   modele 3D i sprzedaż to kolejne etapy z osobnym wywiadem.
2. **Etapy w projekcie zostają**; krok dostaje **nazwę** (`title`).
3. **Odhaczanie kroków na każdej figurce osobno** („4 z 6 figurek”); przy jednej figurce działa jak dotąd.
4. **Figurki:** oficjalne listy (np. Warhammer) uzupełnia admin. Użytkownik może swobodnie dodać **własną figurkę**
   (wydruk 3D, figurka z planszówki) – **widzi ją tylko on** (jak własne narzędzia). Zgłoszenia do admina
   (`custom_miniature_name` + `request_catalog_addition`) zostają bez zmian.
5. **Podkłady i lakiery to farby** (`Paint.type`: `primer` już jest, dochodzi `varnish`).
6. **Farba na półce:** status **Mam / Kończy się / Potrzebuję**; brak wpisu = „Nie mam”. Lista zakupów = „Kończy się” + „Potrzebuję”.
7. **Narzędzia i figurki na półce** użytkownik dodaje i edytuje sam, z **ilością i notatką**.
8. **Statusy figurek na półce:** niepomalowana, zagruntowana, w trakcie, pomalowana.
9. **Typy figurek** (Rycerz, Ork, Nieumarły, Potwór…) – słownik edytowany przez admina, do filtrowania poradników.
10. **Figurka w projekcie jest „gotowa”**, gdy ma odhaczone wszystkie kroki projektu; można to **ręcznie nadpisać**.
11. **Lista zakupów** jest dla wszystkich, ale przechodzi przez jedno miejsce sprawdzania uprawnień (przyszły plan Pro).

## Decyzje techniczne (Opus)
- Własna figurka = `Miniature` z `owner` (puste = katalog), wzór jak `Tool.owner` i `Tool.objects.visible_to(user)`.
  Projekt może wskazywać własną figurkę właściciela. Własnej figurki użytej w projekcie lub na półce nie da się usunąć (400).
- `Project.quantity` zostaje w bazie i jest zawsze równe liczbie figurek projektu (synchronizowane w serwisie).
  Zmiana `quantity` w PATCH dokłada figurki „Figurka N” na końcu albo usuwa ostatnie. Limit 1–999 bez zmian.
- `Step.is_done` zostaje w bazie (tani postęp listy) i jest wyliczane: krok zrobiony = odhaczony na wszystkich figurkach.
  `PATCH steps/{id}` z `is_done` odhacza/czyści wszystkie figurki (zgodność z obecną aplikacją).
- Dodanie figurki do projektu cofa „zrobione” kroków (nowa figurka ich nie ma); usunięcie figurki może je uzupełnić.
- Migracja danych: każdy istniejący projekt dostaje `quantity` figurek „Figurka 1…N”; kroki z `is_done` są odhaczone na wszystkich.
- Uprawnienia: `apps/core/entitlements.py` – `has_feature(user, feature)`, teraz zawsze `True`.

## Model danych
- **MiniatureKind** (nowe, katalog): `name` (unikalna), `order`, `is_active`. Seed: Rycerz, Ork, Nieumarły, Potwór, Inne.
- **Miniature** (zmiana): `+kind` (FK MiniatureKind, opcjonalne), `+owner` (FK User, puste = katalog).
- **Paint** (zmiana): `type` + `varnish` (lakier). **Bez pola `code`** – kody producenta i EAN to osobna tabela
  `PaintCode` z funkcji [03 – Duplikaty farb](03-duplikaty-farb.md) (decyzja z wywiadu 2026-12-16).
- **ShelfPaint** (nowe): `user`, `paint`, `status` (`owned` mam / `low` kończy się / `wanted` potrzebuję), `updated_at`; unikalne (user, paint).
- **ShelfTool** (nowe): `user`, `tool` (katalog lub własne), `quantity` 1–99, `note` (≤200); unikalne (user, tool).
- **ShelfMiniature** (nowe): `user`, `miniature` (katalog lub własna), `quantity` 1–999, `status`
  (`unpainted` / `primed` / `in_progress` / `painted`), `note`; bez unikalności (np. 5 pomalowanych i 5 niepomalowanych tej samej figurki).
- **ProjectFigure** (nowe): `project`, `name` (≤100), `photo`, `order`, `is_painted_override` (null = automatycznie, true/false = ręcznie).
  `is_painted` = nadpisanie albo (projekt ma ≥1 krok i figurka ma odhaczone wszystkie kroki).
- **Step** (zmiana): `+title` (≤150, opcjonalne), `+done_figures` (M2M ProjectFigure).

## API
Wszystkie endpointy półki wymagają logowania; cudzy wpis → 404.

| Metoda | Ścieżka | Opis |
|--------|---------|------|
| GET | `/api/catalog/miniature-kinds/` | typy figurek (bez paginacji, bez logowania) |
| GET | `/api/catalog/miniatures/?kind=&source=catalog\|mine` | katalog + moje własne figurki (`is_custom`, `kind`) |
| POST | `/api/catalog/miniatures/` | dodaj własną figurkę: `name`, `kind?`, `game_system?`, `faction?`, `manufacturer?`, `image?` |
| PATCH, DELETE | `/api/catalog/miniatures/{id}/` | tylko własne (katalog → 403); usunięcie użytej → 400 |
| GET | `/api/catalog/paints/` | + pole `shelf_status` (null bez logowania / poza półką) |
| GET | `/api/shelf/paints/?status=owned,low&brand=&type=&search=` | farby na półce: `{paint, status, updated_at}`; szukanie po nazwie, marce, linii |
| PUT | `/api/shelf/paints/{paint_id}/` | `{status}` – ustaw (tworzy albo zmienia) |
| DELETE | `/api/shelf/paints/{paint_id}/` | „Nie mam” |
| GET | `/api/shelf/shopping-list/` | farby `low` + `wanted` (uprawnienie `shopping_list`) |
| GET | `/api/shelf/summary/` | liczniki: farby wg statusu, narzędzia, figurki wg statusu (suma ilości) |
| GET, POST | `/api/shelf/tools/` | `{tool, quantity, note}`; duplikat → 400 |
| PATCH, DELETE | `/api/shelf/tools/{id}/` | ilość, notatka |
| GET, POST | `/api/shelf/miniatures/?status=&kind=&search=` | `{miniature, quantity, status, note}` |
| PATCH, DELETE | `/api/shelf/miniatures/{id}/` | |
| GET, POST | `/api/projects/{id}/figures/` | figurki projektu (odczyt: jak projekt; dodawanie: właściciel) |
| POST | `/api/projects/{id}/figures/reorder/` | `{ids}` |
| PATCH, DELETE | `/api/project-figures/{id}/` | `name`, `is_painted_override`, `photo` (multipart); ostatniej nie da się usunąć (400) |
| PUT | `/api/steps/{id}/figures-done/` | `{figure_ids}` – na których figurkach krok jest zrobiony |

Zmiany w istniejących odpowiedziach projektów:
- krok: `+title`, `+done_figures` (lista ID);
- lista i szczegóły projektu: `+figures_progress {painted, total}`; szczegóły: `+figures` (lista);
- `POST /api/projects/`: opcjonalnie `figures: [{name}]` (wtedy `quantity` = ich liczba); `miniature` może być własną figurką;
- kopiowanie projektu kopiuje figurki (nazwy, kolejność), bez zdjęć, nadpisań i odhaczeń.

## Poza zakresem (kolejne etapy)
Poradniki i dopasowanie farb, ekran Start, społeczność, modele 3D, sprzedaż; polecanie własnej figurki do katalogu;
kody farb (funkcja 03).
