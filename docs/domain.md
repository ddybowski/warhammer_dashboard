# Model danych (domena)

## accounts
- **User** – `email` (login, unikalny bez wielkości liter), `username` (publiczny nick, unikalny bez wielkości liter),
  `display_name`, `bio`, `avatar`, `is_email_verified`, `is_active`, `is_staff`, `date_joined`.

## catalog (zapis: admin, odczyt: wszyscy)
- **GameSystem** – system gry (Warhammer 40k, Age of Sigmar…).
- **Faction** – frakcja w systemie gry (`game_system`, `name`).
- **Manufacturer** – producent figurek.
- **MiniatureKind** – typ figurki (słownik admina): `name` (unikalna), `order`, `is_active`. Seed: Rycerz, Ork, Nieumarły, Potwór, Inne.
- **Miniature** – figurka: `name`, `kind?`, `game_system?`, `faction?`, `manufacturer?`, `image`, `is_active`,
  `owner?` (puste = katalog; ustawione = własna figurka użytkownika, widoczna tylko dla niego; `Miniature.objects.visible_to(user)`).
  Własnej figurki użytej w projekcie lub na półce nie da się usunąć (400).
- **MiniatureRequest** – zgłoszenie użytkownika o dodanie figurki: `user`, `name`, `game_system`/`faction` (tekst),
  `note`, `status` (pending/approved/rejected), `miniature?` (po akceptacji), `admin_note`.
- **PaintBrand → PaintRange → Paint** – marka (Citadel) → linia (Base) → farba: `name`, `type`
  (base/layer/shade/contrast/dry/metallic/technical/primer/varnish/air/other),
  `hex_color` (#RRGGBB), `is_active`. Kody farb: funkcja 03 (PaintCode), jeszcze niezaimplementowana.
  Import: `python manage.py import_paints plik.csv` (kolumny `brand,range,name,type,hex`, separator `,` lub `;`).
- **Technique** – technika malowania: `name`, `description`, `order`, `is_active` (seed: 15 technik).
- **Tool** – narzędzie: `name`, `category` (brush/airbrush/sponge/palette/modeling/other), `brand`,
  `owner?` (puste = katalog; ustawione = własne narzędzie użytkownika, widoczne tylko dla niego).

## shelf (półka użytkownika; wszystko prywatne)
- **ShelfPaint** – farba na półce: `user`, `paint`, `status` (`owned` mam / `low` kończy się / `wanted` potrzebuję),
  unikalne (user, paint). Brak wpisu = „nie mam”. Lista zakupów = `low` + `wanted`.
- **ShelfTool** – narzędzie na półce: `user`, `tool` (katalog lub własne), `quantity` 1–99, `note` ≤200; unikalne (user, tool).
- **ShelfMiniature** – figurka na półce: `user`, `miniature` (katalog lub własna, PROTECT), `quantity` 1–999,
  `status` (`unpainted`/`primed`/`in_progress`/`painted`), `note` ≤200; bez unikalności.
- Uprawnienia do funkcji: `apps/core/entitlements.py` – `has_feature(user, Feature.X)` (teraz zawsze `True` dla zalogowanych);
  `SHOPPING_LIST`, `ONLY_OWNED_FILTER`, `UNLIMITED_PROJECTS`.

## projects
```
Project ─┬─ ProjectPhoto (image, caption, is_cover)
         ├─ ProjectFigure (name, photo, order, is_painted_override)   ← sztuki w projekcie
         ├─ tools (M2M Tool)
         └─ Stage (name, description, order)
               └─ Step (order, title, technique?, note, is_done, done_at)
                     ├─ StepPaint (paint, order, note)   ← farby kroku, kolejność
                     ├─ done_figures (M2M ProjectFigure)   ← na których figurkach krok jest zrobiony
                     ├─ tools (M2M Tool)
                     └─ StepPhoto (image, caption)
```
- **Project** – `owner`, `name`, `miniature?` XOR `custom_miniature_name`, `miniature_request?`, `quantity`,
  `status` (planned/in_progress/paused/completed), `visibility` (private/public), `description`,
  `started_at`, `finished_at`, `tools`, `copied_from?`, `created_at`, `updated_at`.
  Właściwość `miniature_name` – nazwa z katalogu albo własna.
  `miniature` może wskazywać figurkę z katalogu albo własną figurkę właściciela (`Miniature.objects.visible_to`).
  `quantity` jest zawsze równe liczbie figurek projektu (synchronizacja: `apps/projects/services.py`).
- **ProjectFigure** – `project`, `name` (≤100), `photo?`, `order`, `is_painted_override` (null = automatycznie).
  Zawsze ≥1 na projekt (ostatniej nie da się usunąć). `is_painted` (wyliczane, tylko odczyt) = nadpisanie albo
  (projekt ma ≥1 krok i figurka jest w `done_figures` każdego kroku).
- **Step** – `title` (≤150, opcjonalna nazwa), `done_figures`. `is_done` zostaje kolumną w bazie, ale jest **wyliczane**:
  krok zrobiony = projekt ma ≥1 figurkę i wszystkie są w `done_figures`; `done_at` ustawiane/czyszczone razem z nim.
  Dodanie figurki do projektu cofa „zrobione” kroków, usunięcie figurki może je uzupełnić.
  Migracja `projects.0003`: istniejące projekty dostały `quantity` figurek „Figurka 1…N”, kroki z `is_done` – odhaczone na wszystkich.
