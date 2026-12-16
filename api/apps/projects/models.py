"""Projekt malowania = figurka (lub kilka sztuk tej samej), którą użytkownik maluje.

Projekt → Etapy (część figurki, np. „Kaptur”) → Kroki (jedna warstwa: farby + technika + narzędzia).
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.catalog.models import Miniature, MiniatureRequest, Paint, Technique, TimeStampedModel, Tool


class Project(TimeStampedModel):
    class Status(models.TextChoices):
        PLANNED = "planned", "planowany"
        IN_PROGRESS = "in_progress", "w trakcie"
        PAUSED = "paused", "wstrzymany"
        COMPLETED = "completed", "ukończony"

    class Visibility(models.TextChoices):
        PRIVATE = "private", "prywatny"
        PUBLIC = "public", "publiczny"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="właściciel", on_delete=models.CASCADE, related_name="projects"
    )
    name = models.CharField("nazwa", max_length=150)
    miniature = models.ForeignKey(
        Miniature,
        verbose_name="figurka z katalogu",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
    )
    custom_miniature_name = models.CharField(
        "własna nazwa figurki", max_length=200, blank=True, help_text="Gdy figurki nie ma w katalogu."
    )
    miniature_request = models.ForeignKey(
        MiniatureRequest,
        verbose_name="zgłoszenie do katalogu",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
    )
    quantity = models.PositiveSmallIntegerField("liczba sztuk", default=1)
    status = models.CharField("status", max_length=12, choices=Status.choices, default=Status.PLANNED)
    visibility = models.CharField("widoczność", max_length=8, choices=Visibility.choices, default=Visibility.PRIVATE)
    description = models.TextField("opis / notatki", blank=True)
    started_at = models.DateField("data rozpoczęcia", null=True, blank=True)
    finished_at = models.DateField("data zakończenia", null=True, blank=True)
    tools = models.ManyToManyField(Tool, verbose_name="narzędzia", blank=True, related_name="projects")
    copied_from = models.ForeignKey(
        "self", verbose_name="skopiowany z", on_delete=models.SET_NULL, null=True, blank=True, related_name="copies"
    )

    class Meta:
        verbose_name = "projekt"
        verbose_name_plural = "projekty"
        ordering = ["-updated_at"]

    def __str__(self):
        return self.name

    @property
    def miniature_name(self) -> str:
        return self.miniature.name if self.miniature_id else self.custom_miniature_name

    def clean(self):
        if not self.miniature_id and not self.custom_miniature_name:
            raise ValidationError("Wybierz figurkę z katalogu albo wpisz własną nazwę.")
        if self.started_at and self.finished_at and self.finished_at < self.started_at:
            raise ValidationError({"finished_at": "Data zakończenia nie może być wcześniejsza niż rozpoczęcia."})

    def apply_status_dates(self):
        """Uzupełnia daty przy zmianie statusu (tylko gdy są puste – ręcznie wpisane zostają)."""
        today = timezone.localdate()
        if self.status in (self.Status.IN_PROGRESS, self.Status.COMPLETED) and not self.started_at:
            self.started_at = today
        if self.status == self.Status.COMPLETED and not self.finished_at:
            self.finished_at = today


def project_photo_upload_to(instance, filename):
    return f"projects/{instance.project_id}/{filename}"


class ProjectPhoto(TimeStampedModel):
    project = models.ForeignKey(Project, verbose_name="projekt", on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField("zdjęcie", upload_to=project_photo_upload_to)
    caption = models.CharField("podpis", max_length=200, blank=True)
    is_cover = models.BooleanField("okładka", default=False)

    class Meta:
        verbose_name = "zdjęcie projektu"
        verbose_name_plural = "zdjęcia projektu"
        ordering = ["-is_cover", "created_at"]


def project_figure_upload_to(instance, filename):
    return f"projects/{instance.project_id}/figures/{filename}"


class ProjectFigure(TimeStampedModel):
    """Pojedyncza sztuka w projekcie (np. „Figurka 3”) – krok odhacza się na każdej osobno."""

    project = models.ForeignKey(Project, verbose_name="projekt", on_delete=models.CASCADE, related_name="figures")
    name = models.CharField("nazwa", max_length=100)
    photo = models.ImageField("zdjęcie", upload_to=project_figure_upload_to, blank=True)
    order = models.PositiveIntegerField("kolejność", default=0)
    is_painted_override = models.BooleanField(
        "pomalowana (ręcznie)",
        null=True,
        blank=True,
        help_text="Puste = automatycznie (wszystkie kroki odhaczone); tak/nie = ręczne nadpisanie.",
    )

    class Meta:
        verbose_name = "figurka w projekcie"
        verbose_name_plural = "figurki w projekcie"
        ordering = ["order", "id"]

    def __str__(self):
        return self.name


class Stage(TimeStampedModel):
    project = models.ForeignKey(Project, verbose_name="projekt", on_delete=models.CASCADE, related_name="stages")
    name = models.CharField("nazwa", max_length=150, help_text="np. Kaptur, Pancerz, Skóra")
    description = models.TextField("opis", blank=True)
    order = models.PositiveIntegerField("kolejność", default=0)

    class Meta:
        verbose_name = "etap"
        verbose_name_plural = "etapy"
        ordering = ["order", "id"]

    def __str__(self):
        return self.name


class Step(TimeStampedModel):
    stage = models.ForeignKey(Stage, verbose_name="etap", on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField("kolejność", default=0)
    title = models.CharField("nazwa kroku", max_length=150, blank=True)
    technique = models.ForeignKey(Technique, verbose_name="technika", on_delete=models.SET_NULL, null=True, blank=True)
    note = models.TextField("notatka", blank=True)
    paints = models.ManyToManyField(Paint, through="StepPaint", verbose_name="farby", blank=True)
    tools = models.ManyToManyField(Tool, verbose_name="narzędzia", blank=True, related_name="steps")
    done_figures = models.ManyToManyField(
        ProjectFigure, verbose_name="figurki z odhaczonym krokiem", blank=True, related_name="done_steps"
    )
    is_done = models.BooleanField(
        "zrobione", default=False, help_text="Wyliczane: krok odhaczony na wszystkich figurkach projektu."
    )
    done_at = models.DateTimeField("zrobione o", null=True, blank=True)

    class Meta:
        verbose_name = "krok"
        verbose_name_plural = "kroki"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.stage} #{self.order}"


class StepPaint(models.Model):
    step = models.ForeignKey(Step, on_delete=models.CASCADE, related_name="step_paints")
    paint = models.ForeignKey(Paint, verbose_name="farba", on_delete=models.PROTECT)
    order = models.PositiveSmallIntegerField("kolejność", default=0)
    note = models.CharField("uwaga", max_length=100, blank=True, help_text="np. „1:1”, „rozcieńczona”")

    class Meta:
        verbose_name = "farba w kroku"
        verbose_name_plural = "farby w kroku"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.paint} (krok {self.step_id})"


def step_photo_upload_to(instance, filename):
    return f"projects/{instance.step.stage.project_id}/steps/{instance.step_id}/{filename}"


class StepPhoto(TimeStampedModel):
    step = models.ForeignKey(Step, verbose_name="krok", on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField("zdjęcie", upload_to=step_photo_upload_to)
    caption = models.CharField("podpis", max_length=200, blank=True)

    class Meta:
        verbose_name = "zdjęcie kroku"
        verbose_name_plural = "zdjęcia kroków"
        ordering = ["created_at"]
