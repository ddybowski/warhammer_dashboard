import csv
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import Paint, PaintBrand, PaintRange

REQUIRED = {"brand", "range", "name"}
TYPES = {value for value, _ in Paint.Type.choices}


class Command(BaseCommand):
    help = (
        "Importuje farby z pliku CSV (kolumny: brand,range,name,type,hex). "
        "Istniejące farby (marka+linia+nazwa) są aktualizowane, nowe – dodawane."
    )

    def add_arguments(self, parser):
        parser.add_argument("path", help="ścieżka do pliku CSV (UTF-8, separator , lub ;)")
        parser.add_argument("--dry-run", action="store_true", help="tylko sprawdź plik, nic nie zapisuj")

    def handle(self, path, dry_run, **options):
        file = Path(path)
        if not file.exists():
            raise CommandError(f"Nie ma pliku: {file}")

        text = file.read_text(encoding="utf-8-sig")
        if not text.strip():
            raise CommandError("Plik jest pusty")
        try:
            dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=",;")
        except csv.Error:
            raise CommandError("Nie rozpoznano separatora (użyj , lub ;) w nagłówku pliku") from None
        rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
        if not rows:
            raise CommandError("Plik jest pusty")
        missing = REQUIRED - {h.strip().lower() for h in rows[0].keys()}
        if missing:
            raise CommandError(f"Brak kolumn: {', '.join(sorted(missing))}")

        created = updated = 0
        errors = []
        with transaction.atomic():
            for line_no, raw in enumerate(rows, start=2):
                row = {k.strip().lower(): (v or "").strip() for k, v in raw.items() if k}
                if not all(row.get(k) for k in REQUIRED):
                    errors.append(f"wiersz {line_no}: puste brand/range/name")
                    continue
                paint_type = row.get("type", "").lower() or Paint.Type.OTHER
                if paint_type not in TYPES:
                    allowed = ", ".join(sorted(TYPES))
                    errors.append(f"wiersz {line_no}: nieznany type '{paint_type}' (dozwolone: {allowed})")
                    continue
                hex_color = row.get("hex", "")
                if hex_color and not hex_color.startswith("#"):
                    hex_color = f"#{hex_color}"

                brand, _ = PaintBrand.objects.get_or_create(name=row["brand"])
                paint_range, _ = PaintRange.objects.get_or_create(brand=brand, name=row["range"])
                paint = Paint.objects.filter(range=paint_range, name=row["name"]).first()
                is_new = paint is None
                if is_new:
                    paint = Paint(range=paint_range, name=row["name"])
                paint.type = paint_type
                paint.hex_color = hex_color.upper()
                try:
                    paint.full_clean()
                except ValidationError as exc:
                    errors.append(f"wiersz {line_no}: {exc.messages}")
                    continue
                paint.save()
                created += is_new
                updated += not is_new

            if dry_run:
                transaction.set_rollback(True)

        for err in errors:
            self.stderr.write(err)
        prefix = "[DRY RUN] " if dry_run else ""
        summary = f"{prefix}Nowe: {created}, zaktualizowane: {updated}, błędy: {len(errors)}"
        self.stdout.write(self.style.SUCCESS(summary))
