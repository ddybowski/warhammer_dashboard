# Dokumentacja – mapa

| Plik | Co zawiera | Kiedy aktualizować |
|------|------------|--------------------|
| [../CLAUDE.md](../CLAUDE.md) | zasady pracy, stack, struktura | przy zmianie zasad/stacku |
| [architecture.md](architecture.md) | architektura, usługi dockera, przepływ danych | nowa usługa / integracja |
| [domain.md](domain.md) | model danych i słownik pojęć | każda zmiana modeli |
| [api.md](api.md) | lista endpointów i konwencje API | każdy nowy/zmieniony endpoint |
| [decisions.md](decisions.md) | dziennik decyzji (co, dlaczego, kiedy) | każda decyzja z wywiadu / techniczna |
| [auth.md](auth.md) | konta i logowanie JWT (dla aplikacji mobilnej) | zmiany w kontach |
| [frontend.md](frontend.md) | zasady frontu mobilnego, struktura `mobile/`, uruchomienie na telefonie, ekrany | nowe ekrany |
| [ci.md](ci.md) | CI: sprawdzanie migracji bazy na każdym PR, uruchamianie lokalne | zmiana workflow / skryptów migracji |
| [features/](features/) | specyfikacje funkcji z wywiadów | przed i po implementacji funkcji |

## Funkcje
| # | Funkcja | Status |
|---|---------|--------|
| 00 | [Konta i logowanie](auth.md) | API gotowe |
| 01 | [Projekty malowania](features/01-projekty-malowania.md) | API gotowe (testy w `api/`), front – w aplikacji mobilnej v1 |
| 02 | [Aplikacja mobilna v1](features/02-aplikacja-mobilna-v1.md) | Aplikacja mobilna v1 – zbudowana, do przetestowania na telefonie |
| 03 | [Duplikaty farb](features/03-duplikaty-farb.md) | Specyfikacja (wywiad) – nie zaimplementowane |
| 04 | [Półka](features/04-polka.md) | API gotowe · Mobile, QA – nie rozpoczęte |
