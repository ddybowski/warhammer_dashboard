"""Wypisuje JSON {"app": "ostatnia_migracja"}; kończy się błędem, gdy aplikacja ma >1 liść (konflikt)."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.db.migrations.loader import MigrationLoader  # noqa: E402


def main() -> int:
    loader = MigrationLoader(None, ignore_no_migrations=True)
    leaves: dict[str, list[str]] = {}
    for app, name in loader.graph.leaf_nodes():
        leaves.setdefault(app, []).append(name)

    conflicts = {app: names for app, names in leaves.items() if len(names) > 1}
    if conflicts:
        for app, names in sorted(conflicts.items()):
            print(
                f"BŁĄD: konflikt migracji w aplikacji '{app}': {', '.join(sorted(names))}.\n"
                f"Napraw: python manage.py makemigrations --merge",
                file=sys.stderr,
            )
        return 1

    print(json.dumps({app: names[0] for app, names in sorted(leaves.items())}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
