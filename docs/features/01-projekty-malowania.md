# 01 – Projekty malowania

Status: **API – gotowe**, **front – w aplikacji mobilnej v1** ([02](02-aplikacja-mobilna-v1.md)). Źródło: wywiad z 2026-12-08 (patrz `../decisions.md`).

## Cel
Użytkownik zakłada projekt dla figurki, którą maluje, i zapisuje schemat malowania: z jakich
farb, jaką techniką i jakimi narzędziami malował poszczególne części figurki, krok po kroku.

**Przykład:** Projekt „Skaven Clanrat” (figurka z katalogu, 10 sztuk)
- Etap **Kaptur**: 1) Mephiston Red – *baza*, 2) Nuln Oil – *wash*, 3) Evil Sunz Scarlet – *drybrush* (pędzel do drybrushu)
- Etap **Pancerz**: …

## Pojęcia
- **Projekt** – figurka (lub N sztuk tej samej figurki) malowana według jednego schematu.
- **Etap** – część figurki / obszar malowania (kaptur, pancerz, skóra, podstawka).
- **Krok** – jedna warstwa w etapie: 1+ farb (z kolejnością i uwagą, np. „1:1”), technika, notatka, narzędzia, zdjęcia, znacznik „zrobione”.

## Zasady biznesowe
1. **Figurka:** wybór z katalogu (`miniature`) **albo** własna nazwa (`custom_miniature_name`) – dokładnie jedno.
   - Katalog figurek uzupełnia tylko admin.
   - Przy własnej nazwie użytkownik może zaznaczyć „zgłoś do katalogu” → powstaje `MiniatureRequest` (status *oczekuje*).
   - Admin akceptuje zgłoszenie (akcja „Utwórz figurkę w katalogu i zaakceptuj” lub ręczne wskazanie figurki) →
     projekty z tego zgłoszenia dostają figurkę z katalogu, własna nazwa jest czyszczona.
2. **Liczba sztuk:** 1–999, domyślnie 1.
3. **Status:** planowany → w trakcie ↔ wstrzymany → ukończony (przejścia dowolne).
   - Przejście na *w trakcie* / *ukończony* ustawia `started_at` = dziś, jeśli puste.
   - Przejście na *ukończony* ustawia `finished_at` = dziś, jeśli puste. Ręcznie wpisane daty nie są nadpisywane.
   - `finished_at` nie może być wcześniejsze niż `started_at`.
4. **Widoczność:** prywatny (domyślnie) / publiczny. Publiczny projekt mogą oglądać i kopiować inni; edytuje tylko właściciel.
5. **Farby** – tylko z katalogu farb (marka → linia → farba, kolor HEX). Katalog importuje admin z CSV.
6. **Techniki** – lista z katalogu (edytowalna w panelu admina), krok może nie mieć techniki.
7. **Narzędzia** – z katalogu lub własne użytkownika (widoczne tylko dla niego); przypisywane do projektu i/lub kroku.
8. **Kolejność** etapów w projekcie i kroków w etapie – nowe trafiają na koniec, można zmienić kolejność (reorder z pełną listą ID).
9. **Postęp** projektu = liczba kroków zrobionych / wszystkich. Odhaczenie kroku zapisuje `done_at`.
10. **Zdjęcia:** galeria projektu (jedno zdjęcie = okładka; pierwsze dodane staje się okładką automatycznie) i zdjęcia przy krokach. Max 10 MB.
11. **Kopiowanie jako szablon:** z własnego lub cudzego publicznego projektu. Kopia: prywatna, status *planowany*, bez dat,
    bez zdjęć, kroki nieodhaczone, nazwa „… (kopia)” lub podana; cudze własne narzędzia są pomijane; `copied_from` wskazuje oryginał.

## Przepływ: zakładanie projektu (mobile)
1. Ekran „Nowy projekt”: **nazwa** + **figurka** (pole wyszukiwania po katalogu; gdy brak wyników → „Nie ma mojej figurki”
   → pole własnej nazwy + checkbox „Zgłoś do katalogu”), liczba sztuk, status, widoczność, opis (opcjonalnie).
2. Zapis → ekran projektu (pusty) z przyciskiem „Dodaj etap”.
3. Etap: nazwa (+opis) → w etapie „Dodaj krok”: wybór farb (wyszukiwarka katalogu farb, kilka, z kolejnością i uwagą),
   technika (lista), notatka, narzędzia, zdjęcie.
4. Kroki można odhaczać, przeciągać (kolejność), edytować, usuwać.

## Ekrany (proste, do późniejszej podmiany wyglądu)
- Lista moich projektów (okładka, nazwa, figurka, status, pasek postępu, filtr statusu)
- Nowy / edycja projektu (formularz)
- Szczegóły projektu (nagłówek + galeria + lista etapów z krokami)
- Formularz etapu, formularz kroku (wybór farb, techniki, narzędzi)
- Wyszukiwarki: figurki, farby, narzędzia (+ dodanie własnego narzędzia)
- Przeglądanie publicznych projektów + „Skopiuj jako szablon”

## API
Szczegóły w [../api.md](../api.md) i Swaggerze (`/api/docs/`, tagi *projects*, *catalog*).

## Poza zakresem (na później)
- Kolekcja farb i narzędzi użytkownika („co mam w domu”) – osobna funkcja.
- Komentarze / polubienia publicznych projektów – funkcja społeczności.
- Poradniki – osobna funkcja (mogą powstawać z projektu).
