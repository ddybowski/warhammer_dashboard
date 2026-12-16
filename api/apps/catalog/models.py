"""Katalogi wspólne dla wszystkich użytkowników: figurki, farby, techniki, narzędzia.

Figurki, farby i techniki dodaje tylko admin (panel Django). Narzędzia: katalog admina
+ własne wpisy użytkownika (widoczne tylko dla niego).
"""

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField("utworzono", auto_now_add=True)
    updated_at = models.DateTimeField("zmieniono", auto_now=True)

    class Meta:
        abstract = True


# --- Figurki -----------------------------------------------------------------------


class GameSystem(models.Model):
    name = models.CharField("nazwa", max_length=100, unique=True)

    class Meta:
        verbose_name = "system gry"
        verbose_name_plural = "systemy gier"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Faction(models.Model):
    game_system = models.ForeignKey(
        GameSystem, verbose_name="system gry", on_delete=models.CASCADE, related_name="factions"
    )
    name = models.CharField("nazwa", max_length=100)

    class Meta:
        verbose_name = "frakcja"
        verbose_name_plural = "frakcje"
        ordering = ["game_system__name", "name"]
        constraints = [models.UniqueConstraint(fields=["game_system", "name"], name="catalog_faction_unique")]

    def __str__(self):
        return f"{self.name} ({self.game_system})"


class Manufacturer(models.Model):
    name = models.CharField("nazwa", max_length=100, unique=True)

    class Meta:
        verbose_name = "producent"
        verbose_name_plural = "producenci"
        ordering = ["name"]

    def __str__(self):
        return self.name


class MiniatureKind(models.Model):
    """Typ figurki (Rycerz, Ork, Nieumarły…) – słownik edytowany przez admina."""

    name = models.CharField("nazwa", max_length=60, unique=True)
    order = models.PositiveIntegerField("kolejność", default=0)
    is_active = models.BooleanField("aktywny", default=True)

    class Meta:
        verbose_name = "typ figurki"
        verbose_name_plural = "typy figurek"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class MiniatureQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Figurki z katalogu + własne figurki użytkownika."""
        q = models.Q(owner__isnull=True, is_active=True)
        if user is not None and user.is_authenticated:
            q |= models.Q(owner=user)
        return self.filter(q)


class Miniature(TimeStampedModel):
    name = models.CharField("nazwa", max_length=200)
    game_system = models.ForeignKey(
        GameSystem, verbose_name="system gry", on_delete=models.SET_NULL, null=True, blank=True
    )
    faction = models.ForeignKey(Faction, verbose_name="frakcja", on_delete=models.SET_NULL, null=True, blank=True)
    manufacturer = models.ForeignKey(
        Manufacturer, verbose_name="producent", on_delete=models.SET_NULL, null=True, blank=True
    )
    kind = models.ForeignKey(
        MiniatureKind,
        verbose_name="typ",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="miniatures",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="właściciel",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="custom_miniatures",
        help_text="Puste = figurka z katalogu (widoczna dla wszystkich).",
    )
    image = models.ImageField("zdjęcie poglądowe", upload_to="catalog/miniatures/", blank=True)
    is_active = models.BooleanField("aktywna", default=True)

    objects = MiniatureQuerySet.as_manager()

    class Meta:
        verbose_name = "figurka"
        verbose_name_plural = "figurki"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_custom(self) -> bool:
        return self.owner_id is not None


class MiniatureRequest(TimeStampedModel):
    """Zgłoszenie użytkownika: „dodajcie tę figurkę do katalogu”."""

    class Status(models.TextChoices):
        PENDING = "pending", "oczekuje"
        APPROVED = "approved", "zaakceptowane"
        REJECTED = "rejected", "odrzucone"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="zgłaszający",
        on_delete=models.CASCADE,
        related_name="miniature_requests",
    )
    name = models.CharField("nazwa figurki", max_length=200)
    game_system = models.CharField("system gry (tekst)", max_length=100, blank=True)
    faction = models.CharField("frakcja (tekst)", max_length=100, blank=True)
    note = models.TextField("uwagi", blank=True)
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.PENDING)
    miniature = models.ForeignKey(
        Miniature,
        verbose_name="figurka w katalogu",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Ustaw przy akceptacji – projekty z tego zgłoszenia zostaną podpięte pod tę figurkę.",
    )
    admin_note = models.TextField("odpowiedź admina", blank=True)

    class Meta:
        verbose_name = "zgłoszenie figurki"
        verbose_name_plural = "zgłoszenia figurek"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


# --- Farby -------------------------------------------------------------------------


class PaintBrand(models.Model):
    name = models.CharField("nazwa", max_length=100, unique=True)

    class Meta:
        verbose_name = "marka farb"
        verbose_name_plural = "marki farb"
        ordering = ["name"]

    def __str__(self):
        return self.name


class PaintRange(models.Model):
    brand = models.ForeignKey(PaintBrand, verbose_name="marka", on_delete=models.CASCADE, related_name="ranges")
    name = models.CharField("linia", max_length=100, help_text="np. Base, Layer, Shade, Model Color")

    class Meta:
        verbose_name = "linia farb"
        verbose_name_plural = "linie farb"
        ordering = ["brand__name", "name"]
        constraints = [models.UniqueConstraint(fields=["brand", "name"], name="catalog_paintrange_unique")]

    def __str__(self):
        return f"{self.brand} {self.name}"


class Paint(models.Model):
    class Type(models.TextChoices):
        BASE = "base", "baza"
        LAYER = "layer", "warstwa"
        SHADE = "shade", "wash / shade"
        CONTRAST = "contrast", "kontrast"
        DRY = "dry", "dry"
        METALLIC = "metallic", "metaliczna"
        TECHNICAL = "technical", "techniczna"
        PRIMER = "primer", "podkład"
        VARNISH = "varnish", "lakier"
        AIR = "air", "aerografowa"
        OTHER = "other", "inna"

    range = models.ForeignKey(PaintRange, verbose_name="linia", on_delete=models.CASCADE, related_name="paints")
    name = models.CharField("nazwa", max_length=100)
    type = models.CharField("rodzaj", max_length=10, choices=Type.choices, default=Type.OTHER)
    hex_color = models.CharField(
        "kolor (HEX)",
        max_length=7,
        blank=True,
        validators=[RegexValidator(r"^#[0-9A-Fa-f]{6}$", "Podaj kolor w formacie #RRGGBB")],
    )
    is_active = models.BooleanField("aktywna", default=True)

    class Meta:
        verbose_name = "farba"
        verbose_name_plural = "farby"
        ordering = ["range__brand__name", "range__name", "name"]
        constraints = [models.UniqueConstraint(fields=["range", "name"], name="catalog_paint_unique")]

    def __str__(self):
        return f"{self.range} – {self.name}"


# --- Techniki ----------------------------------------------------------------------


class Technique(models.Model):
    name = models.CharField("nazwa", max_length=60, unique=True)
    description = models.TextField("opis", blank=True)
    order = models.PositiveIntegerField("kolejność", default=0)
    is_active = models.BooleanField("aktywna", default=True)

    class Meta:
        verbose_name = "technika"
        verbose_name_plural = "techniki"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


# --- Narzędzia ---------------------------------------------------------------------


class ToolQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Narzędzia z katalogu + własne narzędzia użytkownika."""
        q = models.Q(owner__isnull=True, is_active=True)
        if user is not None and user.is_authenticated:
            q |= models.Q(owner=user)
        return self.filter(q)


class Tool(TimeStampedModel):
    class Category(models.TextChoices):
        BRUSH = "brush", "pędzel"
        AIRBRUSH = "airbrush", "aerograf"
        SPONGE = "sponge", "gąbka"
        PALETTE = "palette", "paleta"
        MODELING = "modeling", "narzędzie modelarskie"
        OTHER = "other", "inne"

    name = models.CharField("nazwa", max_length=150)
    category = models.CharField("kategoria", max_length=10, choices=Category.choices, default=Category.OTHER)
    brand = models.CharField("marka", max_length=100, blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="właściciel",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="custom_tools",
        help_text="Puste = narzędzie z katalogu (widoczne dla wszystkich).",
    )
    is_active = models.BooleanField("aktywne", default=True)

    objects = ToolQuerySet.as_manager()

    class Meta:
        verbose_name = "narzędzie"
        verbose_name_plural = "narzędzia"
        ordering = ["category", "name"]

    def __str__(self):
        return self.name

    @property
    def is_custom(self) -> bool:
        return self.owner_id is not None
