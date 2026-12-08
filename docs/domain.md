# Model danych (domena)

## accounts
- **User** – `email` (login, unikalny bez wielkości liter), `username` (publiczny nick, unikalny bez wielkości liter),
  `display_name`, `bio`, `avatar`, `is_email_verified`, `is_active`, `is_staff`, `date_joined`.

## catalog (zapis: admin, odczyt: wszyscy)
- **GameSystem** – system gry (Warhammer 40k, Age of Sigmar…).
- **Faction** – frakcja w systemie gry (`game_system`, `name`).
- **Manufacturer** – producent figurek.
- **Miniature** – figurka: `name`, `game_system?`, `faction?`, `manufacturer?`, `image`, `is_active`.
- **MiniatureRequest** – zgłoszenie użytkownika o dodanie figurki: `user`, `name`, `game_system`/`faction` (tekst),
  `note`, `status` (pending/approved/rejected), `miniature?` (po akceptacji), `admin_note`.
- **PaintBrand → PaintRange → Paint** – marka (Citadel) → linia (Base) → farba: `name`, `type`
  (base/layer/shade/contrast/dry/metallic/technical/primer/air/other), `hex_color` (#RRGGBB), `is_active`.
  Import: `python manage.py import_paints plik.csv` (kolumny `brand,range,name,type,hex`, separator `,` lub `;`).
- **Technique** – technika malowania: `name`, `description`, `order`, `is_active` (seed: 15 technik).
- **Tool** – narzędzie: `name`, `category` (brush/airbrush/sponge/palette/modeling/other), `brand`,
  `owner?` (puste = katalog; ustawione = własne narzędzie użytkownika, widoczne tylko dla niego).

## projects
```
Project ─┬─ ProjectPhoto (image, caption, is_cover)
         ├─ tools (M2M Tool)
         └─ Stage (name, description, order)
               └─ Step (order, technique?, note, is_done, done_at)
                     ├─ StepPaint (paint, order, note)   ← farby kroku, kolejność
                     ├─ tools (M2M Tool)
                     └─ StepPhoto (image, caption)
```
- **Project** – `owner`, `name`, `miniature?` XOR `custom_miniature_name`, `miniature_request?`, `quantity`,
  `status` (planned/in_progress/paused/completed), `visibility` (private/public), `description`,
  `started_at`, `finished_at`, `tools`, `copied_from?`, `created_at`, `updated_at`.
  Właściwość `miniature_name` – nazwa z katalogu albo własna.
