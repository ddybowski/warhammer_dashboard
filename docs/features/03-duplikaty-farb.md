# 03 – Duplikaty farb, kody i aliasy

Status: **specyfikacja (wywiad z 2026-12-16), niezaimplementowana**. Dotyczy katalogu `catalog`.
Powiązane: makieta modelu danych (`Model danych Pracowni.html`) dodaje `Paint.code` – ta funkcja go zastępuje.

## Problem
Dwóch użytkowników dodaje tę samą farbę (np. „Carmin") z innym kodem lub nazwą (inny region, inny język,
nowe opakowanie). Katalog ma zawierać **jedną farbę**, a różne kody i nazwy mają się do niej łączyć.

## Ustalenia z wywiadu
- **Kto dodaje farby:** zgłoszenie użytkownika + moderacja admina (jak `MiniatureRequest`). Użytkownik niczego nie wstawia
  bezpośrednio do katalogu.
- **Kody z różnych krajów/opakowań:** jedna farba, wiele kodów (aliasy). Nie tworzymy osobnych farb per region.
- **Farby różnych marek:** nie łączymy w jedną. Najwyżej powiązanie „odpowiednik / podobny do" (osobna, późniejsza funkcja;
  na razie poza zakresem v1 tej funkcji).
- Faktyczne fakty o kodach (patrz rozmowa): kod kreskowy (EAN) jest zwykle globalny dla produktu, ale zmienia się przy
  nowym opakowaniu i zestawach; kody kolorów nie mają wspólnego standardu (każda marka ma własny, Citadel nie ma kodu koloru).

## Model danych (propozycja)
- **Paint** – bez zmian tożsamości: `unique (range, name)`. **Nie dodajemy `Paint.code`**.
  Dodajemy `merged_into` (FK Paint?, po scaleniu stare ID przekierowuje na docelowe).
- **PaintCode** – `paint`, `code` (znormalizowany: bez spacji, wielkie litery; EAN dopełniony do 13 cyfr),
  `kind` (product_code / barcode), `note` („wersja JP", „stare opakowanie"). `unique (brand, code, kind)`.
- **PaintAlias** – `paint`, `name`, `locale`. Wyszukiwanie obejmuje nazwę główną i aliasy.
- **PaintRequest** – zgłoszenie farby: `user`, `brand`/`range` (FK lub tekst), `name`, `type`, `hex_color`, `code`, `kind`,
  `note`, `status` (pending / approved / rejected / merged), `paint?` (po akceptacji lub wskazaniu istniejącej), `admin_note`.

## Zachowanie
1. **Zgłoszenie.** Przed wysłaniem system szuka kandydatów na duplikat: ta sama marka i znormalizowana nazwa
   (wielkość liter, akcenty), pasujący kod/EAN w `PaintCode`, aliasy nazw. HEX tylko jako podpowiedź (sortowanie
   kandydatów), nigdy jako dowód.
2. Użytkownik widzi „Czy to ta farba?". Wybranie istniejącej tworzy `PaintRequest` ze statusem *merged* i proponowanym
   kodem/aliasem do dopisania (nadal przez moderację).
3. **Moderacja.** Admin: zatwierdza jako nową farbę, dopisuje kod/alias do istniejącej, odrzuca.
4. **Scalanie duplikatów** (akcja admina „scal A → B"): przepina `ShelfPaint`, `StepPaint`, `GuideStepPaint` na B,
   przenosi kody i nazwy A jako aliasy B, ustawia `A.merged_into = B`, `A.is_active = False`. Konflikt
   `unique (user, paint)` na półce: sumuj `quantity`, status „owned" wygrywa z „wanted". Operacja w jednej transakcji.
5. **Wyszukiwanie** (`catalog/paints/?search=`, `?code=`): po nazwie, aliasach i wszystkich kodach.

## Do ustalenia przy implementacji
- Czy zgłoszenie kodu do istniejącej farby też wymaga moderacji (zakładamy: tak).
- Limity zgłoszeń na użytkownika (antyspam).
- Czy `merged_into` ma zwracać 301-podobne przekierowanie w API, czy po prostu docelową farbę z polem `redirected_from`.
