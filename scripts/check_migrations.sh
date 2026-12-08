#!/usr/bin/env bash
# Sprawdzanie migracji Django (CI + lokalnie).
# Użycie: scripts/check_migrations.sh [<ref-bazowy>]   (domyślnie origin/main, a gdy go brak: main)
#
# Wymaga: git, pythona z zainstalowanymi api/requirements/dev.txt oraz zmiennych
# POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD.
# UWAGA: baza POSTGRES_DB jest wielokrotnie USUWANA i tworzona od nowa.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API="$ROOT/api"
PYTHON="${PYTHON:-python}"
cd "$ROOT"

if [ -n "${1:-}" ]; then
  BASE_REF="$1"
elif git rev-parse --verify --quiet origin/main >/dev/null; then
  BASE_REF="origin/main"
else
  BASE_REF="main"
fi

TMP="$(mktemp -d)"
WORKTREE="$TMP/base"
cleanup() {
  local code=$?
  git -C "$ROOT" worktree remove --force "$WORKTREE" >/dev/null 2>&1 || true
  git -C "$ROOT" worktree prune >/dev/null 2>&1 || true
  rm -rf "$TMP"
  exit "$code"
}
trap cleanup EXIT

STEP=""
step() {
  STEP="$1"
  echo
  echo "=============================================================="
  echo "== $1"
  echo "=============================================================="
}

# fail "wyjaśnienie" "podpowiedź"
fail() {
  echo
  echo "❌ Krok nie przeszedł: $STEP"
  echo "   $1"
  echo "   Jak naprawić: $2"
  if [ -n "${GITHUB_ACTIONS:-}" ]; then
    echo "::error title=Migracje: $STEP::$1 Jak naprawić: $2"
  fi
  exit 1
}

manage() { (cd "$API" && "$PYTHON" manage.py "$@"); }
reset_db() { (cd "$API" && "$PYTHON" scripts/reset_db.py); }

echo "Ref bazowy: $BASE_REF"
if ! MERGE_BASE="$(git merge-base "$BASE_REF" HEAD 2>/dev/null)"; then
  STEP="Przygotowanie"
  fail "Nie udało się wyznaczyć wspólnego przodka z '$BASE_REF' (brak refa lub płytka historia)." \
    "uruchom 'git fetch origin' (w CI: checkout z fetch-depth: 0) albo podaj istniejący ref: scripts/check_migrations.sh main"
fi
echo "Wspólny przodek (merge-base): $MERGE_BASE"
echo "Baza danych: ${POSTGRES_DB:-warhammer} @ ${POSTGRES_HOST:-localhost}:${POSTGRES_PORT:-5434}"

# --- a ---------------------------------------------------------------------
step "1/7 Brakujące migracje / konflikty"
manage makemigrations --check --dry-run || fail \
  "Modele różnią się od migracji (brakuje migracji) albo wykryto konflikt migracji." \
  "uruchom 'python manage.py makemigrations' (przy konflikcie: 'makemigrations --merge') i dodaj pliki do commita."
(cd "$API" && "$PYTHON" scripts/migration_leaves.py >/dev/null) || fail \
  "Któraś aplikacja ma więcej niż jedną 'końcową' migrację (konflikt gałęzi migracji)." \
  "uruchom 'python manage.py makemigrations --merge' i dodaj wygenerowaną migrację scalającą."
echo "OK"

# --- b ---------------------------------------------------------------------
step "2/7 Migracje od zera"
reset_db
manage migrate --noinput || fail \
  "Zastosowanie wszystkich migracji na pustej bazie nie powiodło się." \
  "sprawdź komunikat błędu powyżej (kolejność zależności, błąd w migracji danych / SQL)."
echo "OK"

# --- c ---------------------------------------------------------------------
step "3/7 Aktualizacja z gałęzi bazowej"
BASE_LEAVES="$TMP/base_leaves.json"
HAS_BASE=0
git worktree add --detach "$WORKTREE" "$MERGE_BASE" >/dev/null 2>&1 || fail \
  "Nie udało się utworzyć git worktree dla $MERGE_BASE." "sprawdź 'git worktree list' i uprawnienia do katalogu tymczasowego."
if [ -f "$WORKTREE/api/manage.py" ]; then
  HAS_BASE=1
  reset_db
  echo "-- migrate kodem BAZY ($MERGE_BASE)"
  (cd "$WORKTREE/api" && "$PYTHON" manage.py migrate --noinput) || fail \
    "Migracje gałęzi bazowej nie przechodzą (problem poza tym PR-em)." \
    "napraw najpierw gałąź bazową ($BASE_REF) albo zaktualizuj gałąź PR."
  (cd "$WORKTREE/api" && "$PYTHON" - >"$BASE_LEAVES" <<'EOF'
import json, os, sys
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.db.migrations.loader import MigrationLoader
leaves = {}
for app, name in MigrationLoader(None, ignore_no_migrations=True).graph.leaf_nodes():
    leaves.setdefault(app, []).append(name)
print(json.dumps({a: sorted(n)[-1] for a, n in leaves.items()}))
EOF
  ) || fail "Nie udało się odczytać stanu migracji gałęzi bazowej." "sprawdź, czy baza ma poprawne ustawienia Django."
  echo "-- migrate kodem PR (HEAD) na bazie w stanie produkcyjnym"
  manage migrate --noinput || fail \
    "Migracje z PR nie dają się zastosować na bazie w stanie gałęzi bazowej." \
    "sprawdź zależności migracji oraz migracje danych względem istniejących danych/schematu."
  echo "OK"
else
  echo "Pominięto: gałąź bazowa nie zawiera api/manage.py (pierwszy PR z API) – brak stanu do aktualizacji."
fi

# --- d ---------------------------------------------------------------------
step "4/7 Wycofanie i ponowne zastosowanie"
if [ "$HAS_BASE" = 1 ]; then
  HEAD_LEAVES="$TMP/head_leaves.json"
  (cd "$API" && "$PYTHON" scripts/migration_leaves.py >"$HEAD_LEAVES")
  PLAN="$("$PYTHON" - "$BASE_LEAVES" "$HEAD_LEAVES" <<'EOF'
import json, sys
base = json.load(open(sys.argv[1]))
head = json.load(open(sys.argv[2]))
for app, leaf in sorted(head.items()):
    if base.get(app) != leaf:
        print(app, base.get(app, "zero"))
EOF
)"
  if [ -z "$PLAN" ]; then
    echo "Brak zmienionych migracji względem bazy – nic do wycofania."
  else
    while read -r app target; do
      [ -z "$app" ] && continue
      echo "-- wycofanie: $app -> $target"
      manage migrate --noinput "$app" "$target" || fail \
        "Nie udało się wycofać migracji aplikacji '$app' do '$target' (wraz z zależnymi) – najpewniej któraś migracja jest nieodwracalna (patrz IrreversibleError powyżej)." \
        "dodaj reverse_code=migrations.RunPython.noop albo właściwą funkcję odwrotną (dla RunSQL: reverse_sql)."
    done <<<"$PLAN"
    echo "-- ponowne zastosowanie"
    manage migrate --noinput || fail \
      "Ponowne zastosowanie migracji po wycofaniu nie powiodło się." \
      "migracje muszą być idempotentne względem wycofania (np. RunPython nie może zakładać stanu sprzed pierwszego uruchomienia)."
    echo "OK"
  fi
else
  echo "Pominięto: brak migracji w gałęzi bazowej do porównania (patrz krok 3)."
fi

# --- e ---------------------------------------------------------------------
step "5/7 Stan końcowy"
manage migrate --check || fail \
  "Po wszystkich krokach zostały niezastosowane migracje." "uruchom 'python manage.py migrate' i sprawdź logi."
manage makemigrations --check --dry-run || fail \
  "Po zastosowaniu migracji modele nadal różnią się od migracji." "uruchom 'python manage.py makemigrations' i dodaj pliki."
echo "OK"

# --- f ---------------------------------------------------------------------
step "6/7 Podgląd SQL nowych migracji"
NEW_FILES="$({
  git diff --name-only --diff-filter=A "$MERGE_BASE" HEAD -- 'api/apps/*/migrations/*.py'
  git ls-files --others --exclude-standard -- 'api/apps/*/migrations/*.py'
} | grep -v '/__init__\.py$' | sort -u || true)"
SQL_MD="$TMP/sql_preview.md"
{
  echo "## Podgląd SQL nowych migracji"
  echo
  if [ -z "$NEW_FILES" ]; then
    echo "Ten PR nie dodaje nowych migracji."
  else
    while read -r f; do
      [ -z "$f" ] && continue
      app="$(basename "$(dirname "$(dirname "$f")")")"
      name="$(basename "$f" .py)"
      label="$(cd "$API" && "$PYTHON" - "$app" <<'EOF'
import os, sys
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.apps import apps
print(apps.get_app_config(sys.argv[1]).label)
EOF
)"
      echo "### \`$label.$name\`"
      echo
      echo '```sql'
      if ! manage sqlmigrate "$label" "$name" 2>&1; then
        echo "-- (nie udało się wygenerować SQL)"
      fi
      echo '```'
      echo
    done <<<"$NEW_FILES"
  fi
} >"$SQL_MD"
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  cat "$SQL_MD" >>"$GITHUB_STEP_SUMMARY"
  echo "Podgląd SQL dopisano do podsumowania zadania (GITHUB_STEP_SUMMARY)."
else
  cat "$SQL_MD"
fi

# --- g ---------------------------------------------------------------------
step "7/7 Lint migracji (niekompatybilne zmiany)"
if ! (cd "$API" && "$PYTHON" -c "import django_migration_linter" 2>/dev/null); then
  fail "Brak pakietu django-migration-linter." "zainstaluj zależności: pip install -r api/requirements/dev.txt"
fi
manage lintmigrations --git-commit-id "$MERGE_BASE" --project-root-path "$API" --no-cache || fail \
  "Wykryto migracje niekompatybilne wstecz (np. usunięcie/zmiana kolumny, NOT NULL bez wartości domyślnej)." \
  "rozbij zmianę na kilka wydań (najpierw usuń użycie w kodzie, potem kolumnę); wyjątek świadomy: zob. docs/ci.md, sekcja 'Wyjątki od lintera'."
echo "OK"

echo
echo "✅ Wszystkie testy migracji przeszły"
