"""Usuwa i tworzy od nowa bazę wskazaną w POSTGRES_DB (używane przez scripts/check_migrations.sh)."""

import os
import sys

import psycopg
from psycopg import sql


def main() -> int:
    name = os.environ.get("POSTGRES_DB", "warhammer")
    if name == "warhammer" and os.environ.get("ALLOW_RESET_MAIN_DB") != "1":
        print(
            "BŁĄD: odmowa usunięcia bazy 'warhammer' (główna baza deweloperska).\n"
            "Ustaw inną nazwę, np. POSTGRES_DB=warhammer_migcheck, "
            "albo świadomie ustaw ALLOW_RESET_MAIN_DB=1.",
            file=sys.stderr,
        )
        return 1

    conn = psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=os.environ.get("POSTGRES_PORT", "5434"),
        user=os.environ.get("POSTGRES_USER", "warhammer"),
        password=os.environ.get("POSTGRES_PASSWORD", "warhammer"),
        dbname="postgres",
        autocommit=True,
    )
    with conn:
        conn.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
            (name,),
        )
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(name)))
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    print(f"Baza '{name}' została utworzona od nowa.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
