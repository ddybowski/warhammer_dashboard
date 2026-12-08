# CI – sprawdzanie migracji

Workflow `.github/workflows/migrations.yml` ("Migracje bazy danych") uruchamia się przy każdym pull requeście
(otwarcie, nowy commit, ponowne otwarcie) oraz ręcznie (`workflow_dispatch`). Nie ma filtra `paths`, dzięki czemu
job **"Sprawdzenie migracji"** można ustawić jako wymagany status check. Job działa na `ubuntu-latest`
z usługą `postgres:17-alpine` (taka sama wersja jak produkcyjna) i wywołuje `scripts/check_migrations.sh origin/<gałąź docelowa PR>`.

## Co sprawdza skrypt `scripts/check_migrations.sh`

| Krok | Co robi | Typowa przyczyna błędu |
|------|---------|------------------------|
| 1/7 Brakujące migracje / konflikty | `makemigrations --check --dry-run` oraz `api/scripts/migration_leaves.py` (każda aplikacja ma dokładnie jedną "końcową" migrację) | zmiana modelu bez migracji; dwie migracje `0002_*` zależne od `0001` |
| 2/7 Migracje od zera | czyści bazę i wykonuje `migrate` kodem z PR | błąd w migracji, zła kolejność zależności |
| 3/7 Aktualizacja z gałęzi bazowej | tworzy `git worktree` z `merge-base`, wykonuje `migrate` kodem bazy, potem `migrate` kodem PR na tej samej bazie (symulacja wdrożenia PR na produkcję) | migracja zakłada stan, którego nie ma na bazie produkcyjnej |
| 4/7 Wycofanie i ponowne zastosowanie | dla aplikacji ze zmienionym liściem: `migrate <app> <migracja_bazy>` (lub `zero` dla nowej aplikacji), potem `migrate` w przód | **migracja nieodwracalna** (`RunPython` bez `reverse_code`, `RunSQL` bez `reverse_sql`) |
| 5/7 Stan końcowy | `migrate --check` i ponownie `makemigrations --check --dry-run` | po wycofaniu/zastosowaniu zostały różnice |
| 6/7 Podgląd SQL nowych migracji | `sqlmigrate` dla każdej migracji dodanej w PR; wynik trafia do podsumowania zadania (`GITHUB_STEP_SUMMARY`) albo na stdout | (krok informacyjny; migracje danych pokazują tylko `BEGIN; COMMIT;`) |
| 7/7 Lint migracji | `django-migration-linter` (`lintmigrations --git-commit-id <merge-base>`) – **blokuje** zmiany niekompatybilne wstecz | `DROP COLUMN`, zmiana typu, `NOT NULL` bez wartości domyślnej, zmiana nazwy kolumny/tabeli itp. |

Na końcu skrypt wypisuje `✅ Wszystkie testy migracji przeszły`. Przy błędzie pokazuje nagłówek kroku,
wyjaśnienie i podpowiedź "Jak naprawić" (w GitHubie również jako adnotacja `::error`).

Pierwszy PR z API (gdy gałąź bazowa nie ma jeszcze `api/manage.py`) pomija kroki 3 i 4 i wypisuje informację o tym.

## Uruchomienie lokalnie

Skrypt potrzebuje `git`, repozytorium (historia + `merge-base`) oraz Pythona z zainstalowanymi zależnościami,
więc **samo `docker compose exec api ...` nie wystarczy** (kontener nie ma katalogu `.git` ani katalogu głównego repo).
Uruchom z katalogu głównego repozytorium na maszynie z Pythonem 3.13:

```bash
python -m venv .venv && source .venv/bin/activate      # Windows (Git Bash): source .venv/Scripts/activate
pip install -r api/requirements/dev.txt

export POSTGRES_HOST=localhost POSTGRES_PORT=5434 POSTGRES_USER=warhammer POSTGRES_PASSWORD=warhammer
export POSTGRES_DB=warhammer_migcheck                   # OSOBNA baza – będzie wielokrotnie usuwana!
scripts/check_migrations.sh main                         # albo: bash scripts/check_migrations.sh main
```

Uwagi:
- Baza deweloperska z `docker compose up` musi działać (port 5434). Skrypt łączy się z bazą `postgres` i tworzy/usuwa tylko bazę z `POSTGRES_DB`.
- `api/scripts/reset_db.py` **odmawia** pracy na bazie `warhammer` (chyba że świadomie ustawisz `ALLOW_RESET_MAIN_DB=1`).
- Nowe pliki migracji muszą być przynajmniej dodane do gita (`git add`), inaczej krok 7 (linter korzysta z `git diff`) ich nie zobaczy. Krok 6 uwzględnia także pliki nieśledzone.
- Bez argumentu bazą jest `origin/main` (gdy istnieje), inaczej `main`.

## Jak czytać błędy

1. Znajdź w logu ostatni nagłówek `== N/7 ...` i komunikat `❌ Krok nie przeszedł`.
2. Wyżej jest właściwy błąd Django (traceback, `IrreversibleError`, `Conflicting migrations detected`, lista błędów linter-a).
3. Zastosuj podpowiedź "Jak naprawić" i uruchom skrypt ponownie lokalnie.

## Wyjątki od lintera (krok 7)

Polityka: niekompatybilność wsteczna **blokuje** merge. Jeśli zmiana jest świadoma (np. tabela jest jeszcze pusta,
a wdrożenie odbywa się w oknie serwisowym), oznacz wyjątek i opisz powód w PR:

- **Cała migracja** – dodaj operację `IgnoreMigration()` na początku listy `operations`:
  ```python
  from django_migration_linter import IgnoreMigration
  operations = [IgnoreMigration(), migrations.RemoveField(...)]
  ```
- **Po nazwie** – w `api/config/settings.py`: `MIGRATION_LINTER_OPTIONS = {"ignore_name": ["0005_usun_pole"]}`
  (lub `ignore_name_contains`).
- **Pojedynczy test** – `MIGRATION_LINTER_OPTIONS = {"exclude_migration_tests": ["NOT_NULL"]}` (dotyczy wszystkich migracji; używać oszczędnie).

## Zasady pisania migracji

- Każda migracja jest **odwracalna**. Migracje danych (`RunPython`) mają `reverse_code` (choćby `migrations.RunPython.noop`); `RunSQL` ma `reverse_sql`.
- Nie usuwaj ani nie zmieniaj kolumny w tym samym wydaniu, w którym kod przestaje jej używać: najpierw wydanie bez użycia kolumny, w następnym usunięcie.
- Nowe pola `NOT NULL` dodawaj z `default` (albo najpierw jako `null=True`, uzupełnij dane, potem zaostrz).
- Nie edytuj migracji, które trafiły do `main` – dodaj nową.
- Konflikt (dwie migracje o tym samym poprzedniku po zmergowaniu gałęzi) → `python manage.py makemigrations --merge`.
- Przed PR-em uruchom `scripts/check_migrations.sh main`.

## Wymaganie checka przed merge

GitHub → repozytorium → **Settings → Branches** → *Add branch protection rule* (albo **Settings → Rules → Rulesets**)
dla `main` → zaznacz **Require status checks to pass before merging** → wyszukaj i dodaj **"Sprawdzenie migracji"**
(check pojawia się na liście dopiero po pierwszym uruchomieniu workflow). Zalecane także **Require branches to be up to date**.
