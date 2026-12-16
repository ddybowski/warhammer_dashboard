# 02 – Aplikacja mobilna v1 (Expo)

Status: **zbudowana, do przetestowania na telefonie** (Expo Go; instrukcja w [../frontend.md](../frontend.md)). Źródło: wywiad z 2026-12-08.

## Ustalenia z wywiadu
- Testowanie: **telefon przez Expo Go** (telefon i komputer w tej samej sieci Wi-Fi). Node.js jest zainstalowany na komputerze.
- Zakres v1: **logowanie i rejestracja (+ reset hasła)**, **lista moich projektów**, **tworzenie projektu**,
  **szczegóły projektu z etapami i krokami**.
- Nawigacja: dolne zakładki **Projekty / Profil** (społeczność później).
- Wygląd: prosty, **jasny/ciemny zgodnie z ustawieniem telefonu**. Później ekrany będą odtwarzane ze zdjęć/Figmy.
- Profil: dane + edycja (nick, wyświetlana nazwa, bio), **awatar ze zdjęcia**, **zmiana hasła**, **wyloguj / wyloguj wszędzie**.
- Zdjęcia projektu i kroków: **aparat i galeria**.
- Kolejność etapów i kroków: **strzałki w górę / w dół** (bez przeciągania).

## Ekrany
| Ekran | Zawartość |
|-------|-----------|
| Logowanie | e-mail, hasło, „Nie pamiętam hasła”, „Załóż konto” |
| Rejestracja | e-mail, nick, hasło (+ wyświetlana nazwa opcjonalnie) → od razu zalogowany |
| Reset hasła | e-mail → komunikat; ekran ustawienia nowego hasła z linku (uid + token, także do wpisania ręcznie w dev) |
| Projekty (zakładka) | lista: okładka, nazwa, figurka, status, pasek postępu; filtr statusu; odświeżanie gestem; przycisk „+” |
| Nowy / edycja projektu | nazwa, figurka (wyszukiwarka katalogu lub „Nie ma mojej figurki” → własna nazwa + „Zgłoś do katalogu”), liczba sztuk, status, widoczność, opis, daty |
| Szczegóły projektu | nagłówek (figurka, status, postęp), galeria zdjęć (dodaj z aparatu/galerii, okładka, usuń), etapy ze strzałkami ↑↓, w etapie kroki ze strzałkami ↑↓ i checkboxem „zrobione”; menu: edytuj, kopiuj jako szablon, usuń |
| Etap (formularz) | nazwa, opis; usuń |
| Krok (formularz) | farby (wyszukiwarka katalogu, kilka, kolejność, uwaga np. „1:1”, kolorowa kropka HEX), technika (lista), notatka, narzędzia (katalog + „dodaj własne”), zdjęcia, zrobione |
| Profil (zakładka) | awatar, nick, nazwa, bio, e-mail (+ status weryfikacji, „wyślij ponownie”); edycja; zmiana hasła; wyloguj; wyloguj wszędzie |

## Zasady techniczne
- Logika (API, stan, walidacja) w `src/api` i `src/hooks`; ekrany tylko składają komponenty z `src/components`;
  kolory/typografia/odstępy w `src/theme` – żeby łatwo podmienić wygląd na projekt z Figmy.
- Tokeny JWT w `expo-secure-store`; przy 401 jednorazowa próba odświeżenia (`/api/auth/token/refresh/`), potem wylogowanie.
- Adres API: `EXPO_PUBLIC_API_URL` (IP komputera w sieci lokalnej, np. `http://192.168.1.20:8001`).
  Zdjęcia z MinIO muszą być dostępne z telefonu → `S3_PUBLIC_URL=http://<IP>:9000/media` w `.env` w katalogu głównym.
- Teksty po polsku.
