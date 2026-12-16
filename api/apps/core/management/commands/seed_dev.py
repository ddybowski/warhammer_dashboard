from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User
from apps.catalog.models import Faction, GameSystem, Miniature, MiniatureKind, Paint, Technique, Tool
from apps.projects import services
from apps.projects.models import Project, Stage, Step, StepPaint
from apps.shelf.models import ShelfMiniature, ShelfPaint, ShelfTool

TEST_EMAIL = "tester@example.com"
TEST_USERNAME = "tester"
TEST_PASSWORD = "Malowanie123!"

MINIATURES = [
    ("Warhammer Age of Sigmar", "Skaven", ["Clanrat", "Stormvermin", "Rat Ogor"]),
    ("Warhammer 40,000", "Space Marines", ["Intercessor"]),
]

# nazwa figurki -> typ (ustawiany tylko, gdy figurka nie ma jeszcze typu)
MINIATURE_KINDS = {"Clanrat": "Inne", "Stormvermin": "Inne", "Rat Ogor": "Inne", "Intercessor": "Rycerz"}

SHELF_PAINT_STATUSES = [ShelfPaint.Status.OWNED] * 5 + [ShelfPaint.Status.LOW] * 2 + [ShelfPaint.Status.WANTED] * 2

TOOLS = [
    ("Pędzel Citadel S Layer", Tool.Category.BRUSH, "Citadel"),
    ("Pędzel Citadel M Base", Tool.Category.BRUSH, "Citadel"),
    ("Pędzel Citadel M Dry", Tool.Category.BRUSH, "Citadel"),
    ("Aerograf", Tool.Category.AIRBRUSH, ""),
]


class Command(BaseCommand):
    help = (
        "Dane deweloperskie (idempotentnie): konto tester@example.com / Malowanie123!, przykładowe figurki, "
        "narzędzia, farby (jeśli tabela pusta) i przykładowy projekt „Skaven Clanrat”."
    )

    def handle(self, *args, **options):
        with transaction.atomic():
            user = self._user()
            self._miniatures()
            self._tools()
        self._paints()
        with transaction.atomic():
            self._project(user)
            self._shelf(user)
        self.stdout.write(self.style.SUCCESS(f"seed_dev gotowe. Konto testowe: {TEST_EMAIL} / {TEST_PASSWORD}"))

    def _user(self):
        user = User.objects.filter(email__iexact=TEST_EMAIL).first()
        if user is None:
            user = User.objects.create_user(
                email=TEST_EMAIL,
                username=TEST_USERNAME,
                password=TEST_PASSWORD,
                display_name="Tester",
                is_email_verified=True,
            )
            self.stdout.write("Utworzono konto testowe.")
        return user

    def _miniatures(self):
        for system_name, faction_name, names in MINIATURES:
            system, _ = GameSystem.objects.get_or_create(name=system_name)
            faction, _ = Faction.objects.get_or_create(game_system=system, name=faction_name)
            for name in names:
                miniature, _ = Miniature.objects.get_or_create(
                    name=name, game_system=system, faction=faction, defaults={"is_active": True}
                )
                kind_name = MINIATURE_KINDS.get(name)
                if kind_name and miniature.kind_id is None:
                    miniature.kind = MiniatureKind.objects.filter(name=kind_name).first()
                    if miniature.kind_id:
                        miniature.save(update_fields=["kind"])

    def _tools(self):
        for name, category, brand in TOOLS:
            Tool.objects.get_or_create(name=name, owner=None, defaults={"category": category, "brand": brand})

    def _shelf(self, user):
        if not ShelfPaint.objects.filter(user=user).exists():
            paints = list(Paint.objects.filter(is_active=True).order_by("pk")[: len(SHELF_PAINT_STATUSES)])
            for paint, status in zip(paints, SHELF_PAINT_STATUSES, strict=False):
                ShelfPaint.objects.get_or_create(user=user, paint=paint, defaults={"status": status})
        if not ShelfTool.objects.filter(user=user).exists():
            for tool in Tool.objects.filter(owner=None, is_active=True).order_by("pk")[:3]:
                ShelfTool.objects.get_or_create(user=user, tool=tool, defaults={"quantity": 1})
        monster = MiniatureKind.objects.filter(name="Potwór").first()
        dragon, _ = Miniature.objects.get_or_create(name="Smok z drukarki 3D", owner=user, defaults={"kind": monster})
        if not ShelfMiniature.objects.filter(user=user).exists():
            for name, quantity, status in [
                ("Clanrat", 10, ShelfMiniature.Status.PRIMED),
                ("Intercessor", 5, ShelfMiniature.Status.UNPAINTED),
            ]:
                miniature = Miniature.objects.filter(name=name, owner=None).first()
                if miniature:
                    ShelfMiniature.objects.get_or_create(
                        user=user, miniature=miniature, defaults={"quantity": quantity, "status": status}
                    )
        self.stdout.write(f"Półka testera gotowa (własna figurka: {dragon.name}).")

    def _paints(self):
        if Paint.objects.exists():
            return
        candidates = [
            Path(settings.BASE_DIR).parent / "docs" / "samples" / "paints_sample.csv",
            Path("/docs/samples/paints_sample.csv"),
        ]
        for path in candidates:
            if path.exists():
                call_command("import_paints", str(path), stdout=self.stdout)
                return
        self.stdout.write("Brak pliku paints_sample.csv – pomijam import farb.")

    @staticmethod
    def _paint(names, paint_type):
        for name in names:
            paint = Paint.objects.filter(name__iexact=name, is_active=True).first()
            if paint:
                return paint
        active = Paint.objects.filter(is_active=True)
        return active.filter(type=paint_type).first() or active.first()

    @staticmethod
    def _technique(*names):
        for name in names:
            technique = Technique.objects.filter(name__icontains=name).first()
            if technique:
                return technique
        return Technique.objects.first()

    def _project(self, user):
        if Project.objects.filter(owner=user, name="Skaven Clanrat").exists():
            return
        miniature = Miniature.objects.filter(name="Clanrat").first()
        project = Project(
            owner=user,
            name="Skaven Clanrat",
            miniature=miniature,
            quantity=3,
            status=Project.Status.IN_PROGRESS,
            description="Przykładowy projekt z konta testowego.",
        )
        project.apply_status_dates()
        project.save()
        figures = services.add_figures(project, ["Szczurzy wojownik 1", "Szczurzy wojownik 2", "Szczurzy wojownik 3"])

        hood = Stage.objects.create(project=project, name="Kaptur", order=1)
        armor = Stage.objects.create(project=project, name="Pancerz", order=2)
        brush_base = Tool.objects.filter(name="Pędzel Citadel M Base", owner=None).first()
        brush_dry = Tool.objects.filter(name="Pędzel Citadel M Dry", owner=None).first()

        red_base = self._paint(["Mephiston Red", "Flat Red"], "base")
        shade = self._paint(["Nuln Oil"], "shade")
        red_layer = self._paint(["Evil Sunz Scarlet", "Blood Angels Red"], "layer")
        black = self._paint(["Abaddon Black", "Matt Black"], "base")
        # (etap, kolejność, farba, technika, notatka, tytuł, na ilu figurkach zrobiony, narzędzie)
        steps = [
            (hood, 1, red_base, "Baza", "", "Czerwona baza", 3, brush_base),
            (hood, 2, shade, "Wash", "", "Cieniowanie", 2, None),
            (hood, 3, red_layer, "Drybrush", "", "Rozjaśnienie krawędzi", 0, brush_dry),
            (armor, 1, black, "Baza", "Cienka warstwa", "Czarny pancerz", 1, brush_base),
        ]
        for stage, order, paint, technique_name, note, title, done_count, tool in steps:
            step = Step.objects.create(
                stage=stage,
                order=order,
                technique=self._technique(technique_name),
                note=note,
                title=title,
            )
            services.set_step_done_figures(step, figures[:done_count])
            if paint:
                StepPaint.objects.create(step=step, paint=paint, order=0)
            if tool:
                step.tools.add(tool)
        self.stdout.write("Utworzono przykładowy projekt „Skaven Clanrat”.")
