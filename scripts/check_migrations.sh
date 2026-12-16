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
step "1/5 Brakujące migracje / konflikty"
manage makemigrations --check --dry-run || fail \
  "Modele różnią się od migracji (brakuje migracji) albo wykryto konflikt migracji." \
  "uruchom 'python manage.py makemigrations' (przy konflikcie: 'makemigrations --merge') i dodaj pliki do commita."
(cd "$API" && "$PYTHON" scripts/migration_leaves.py >/dev/null) || fail \
  "Któraś aplikacja ma więcej niż jedną 'końcową' migrację (konflikt gałęzi migracji)." \
  "uruchom 'python manage.py makemigrations --merge' i dodaj wygenerowaną migrację scalającą."
echo "OK"

# --- b ---------------------------------------------------------------------
step "2/5 Migracje od zera"
reset_db
manage migrate --noinput || fail \
  "Zastosowanie wszystkich migracji na pustej bazie nie powiodło się." \
  "sprawdź komunikat błędu powyżej (kolejność zależności, błąd w migracji danych / SQL)."
echo "OK"

# --- c ---------------------------------------------------------------------
step "3/5 Aktualizacja z gałęzi bazowej"
git worktree add --detach "$WORKTREE" "$MERGE_BASE" >/dev/null 2>&1 || fail \
  "Nie udało się utworzyć git worktree dla $MERGE_BASE." "sprawdź 'git worktree list' i uprawnienia do katalogu tymczasowego."
if [ -f "$WORKTREE/api/manage.py" ]; then
  reset_db
  echo "-- migrate kodem BAZY ($MERGE_BASE)"
  (cd "$WORKTREE/api" && "$PYTHON" manage.py migrate --noinput) || fail \
    "Migracje gałęzi bazowej nie przechodzą (problem poza tym PR-em)." \
    "napraw najpierw gałąź bazową ($BASE_REF) albo zaktualizuj gałąź PR."
  echo "-- migrate kodem PR (HEAD) na bazie w stanie produkcyjnym"
  manage migrate --noinput || fail \
    "Migracje z PR nie dają się zastosować na bazie w stanie gałęzi bazowej." \
    "sprawdź zależności migracji oraz migracje danych względem istniejących danych/schematu."
  echo "OK"
else
  echo "Pominięto: gałąź bazowa nie zawiera api/manage.py (pierwszy PR z API) – brak stanu do aktualizacji."
fi

# --- d ---------------------------------------------------------------------
step "4/5 Stan końcowy"
manage migrate --check || fail \
  "Po wszystkich krokach zostały niezastosowane migracje." "uruchom 'python manage.py migrate' i sprawdź logi."
manage makemigrations --check --dry-run || fail \
  "Po zastosowaniu migracji modele nadal różnią się od migracji." "uruchom 'python manage.py makemigrations' i dodaj pliki."
echo "OK"

# --- e ---------------------------------------------------------------------
step "5/5 Podgląd SQL nowych migracji"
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

echo
echo "✅ Wszystkie testy migracji przeszły"
