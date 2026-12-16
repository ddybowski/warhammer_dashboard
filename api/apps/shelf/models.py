"""Półka użytkownika: farby (ze statusem), narzędzia i figurki (z ilością i notatką)."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.catalog.models import Miniature, Paint, TimeStampedModel, Tool


class ShelfPaint(TimeStampedModel):
    class Status(models.TextChoices):
        OWNED = "owned", "mam"
        LOW = "low", "kończy się"
        WANTED = "wanted", "potrzebuję"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="użytkownik", on_delete=models.CASCADE, related_name="shelf_paints"
    )
    paint = models.ForeignKey(Paint, verbose_name="farba", on_delete=models.CASCADE, related_name="shelf_entries")
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.OWNED)

    class Meta:
        verbose_name = "farba na półce"
        verbose_name_plural = "farby na półce"
        ordering = ["paint__range__brand__name", "paint__range__name", "paint__name"]
        constraints = [models.UniqueConstraint(fields=["user", "paint"], name="shelf_shelfpaint_unique")]

    def __str__(self):
        return f"{self.paint} ({self.get_status_display()})"


class ShelfTool(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="użytkownik", on_delete=models.CASCADE, related_name="shelf_tools"
    )
    tool = models.ForeignKey(Tool, verbose_name="narzędzie", on_delete=models.CASCADE, related_name="shelf_entries")
    quantity = models.PositiveSmallIntegerField(
        "ilość", default=1, validators=[MinValueValidator(1), MaxValueValidator(99)]
    )
    note = models.CharField("notatka", max_length=200, blank=True)

    class Meta:
        verbose_name = "narzędzie na półce"
        verbose_name_plural = "narzędzia na półce"
        ordering = ["tool__category", "tool__name"]
        constraints = [models.UniqueConstraint(fields=["user", "tool"], name="shelf_shelftool_unique")]

    def __str__(self):
        return f"{self.tool} ×{self.quantity}"


class ShelfMiniature(TimeStampedModel):
    class Status(models.TextChoices):
        UNPAINTED = "unpainted", "niepomalowana"
        PRIMED = "primed", "zagruntowana"
        IN_PROGRESS = "in_progress", "w trakcie"
        PAINTED = "painted", "pomalowana"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="użytkownik", on_delete=models.CASCADE, related_name="shelf_miniatures"
    )
    miniature = models.ForeignKey(Miniature, verbose_name="figurka", on_delete=models.PROTECT)
    quantity = models.PositiveSmallIntegerField(
        "ilość", default=1, validators=[MinValueValidator(1), MaxValueValidator(999)]
    )
    status = models.CharField("status", max_length=12, choices=Status.choices, default=Status.UNPAINTED)
    note = models.CharField("notatka", max_length=200, blank=True)

    class Meta:
        verbose_name = "figurka na półce"
        verbose_name_plural = "figurki na półce"
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.miniature} ×{self.quantity} ({self.get_status_display()})"
