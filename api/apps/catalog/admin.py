from django.contrib import admin, messages
from django.db import transaction

from .models import (
    Faction,
    GameSystem,
    Manufacturer,
    Miniature,
    MiniatureKind,
    MiniatureRequest,
    Paint,
    PaintBrand,
    PaintRange,
    Technique,
    Tool,
)


@admin.register(GameSystem)
class GameSystemAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.register(Faction)
class FactionAdmin(admin.ModelAdmin):
    list_display = ["name", "game_system"]
    list_filter = ["game_system"]
    search_fields = ["name"]


@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.register(Miniature)
class MiniatureAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "game_system", "faction", "manufacturer", "owner", "is_active"]
    list_filter = ["kind", "game_system", "manufacturer", "is_active", ("owner", admin.EmptyFieldListFilter)]
    search_fields = ["name"]
    autocomplete_fields = ["game_system", "faction", "manufacturer", "owner"]


@admin.register(MiniatureKind)
class MiniatureKindAdmin(admin.ModelAdmin):
    list_display = ["name", "order", "is_active"]
    list_editable = ["order", "is_active"]
    search_fields = ["name"]


def link_projects_to_miniature(request_obj: MiniatureRequest) -> int:
    """Podpina projekty utworzone z tego zgłoszenia pod figurkę z katalogu."""
    from apps.projects.models import Project

    return Project.objects.filter(miniature_request=request_obj, miniature__isnull=True).update(
        miniature=request_obj.miniature, custom_miniature_name=""
    )


@admin.register(MiniatureRequest)
class MiniatureRequestAdmin(admin.ModelAdmin):
    list_display = ["name", "game_system", "faction", "user", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["name", "user__username"]
    autocomplete_fields = ["miniature"]
    readonly_fields = ["user", "created_at"]
    actions = ["create_miniature_and_approve", "reject"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.status == MiniatureRequest.Status.APPROVED and obj.miniature_id:
            count = link_projects_to_miniature(obj)
            if count:
                messages.info(request, f"Podpięto projekty pod figurkę z katalogu: {count}")

    @admin.action(description="Utwórz figurkę w katalogu i zaakceptuj")
    @transaction.atomic
    def create_miniature_and_approve(self, request, queryset):
        done = 0
        for obj in queryset.filter(status=MiniatureRequest.Status.PENDING):
            game_system = GameSystem.objects.filter(name__iexact=obj.game_system).first() if obj.game_system else None
            faction = None
            if obj.faction:
                faction = Faction.objects.filter(name__iexact=obj.faction, game_system=game_system).first()
            obj.miniature = Miniature.objects.create(name=obj.name, game_system=game_system, faction=faction)
            obj.status = MiniatureRequest.Status.APPROVED
            obj.save()
            link_projects_to_miniature(obj)
            done += 1
        messages.success(request, f"Utworzono figurek: {done}. Uzupełnij ich dane (zdjęcie, producent).")

    @admin.action(description="Odrzuć zgłoszenia")
    def reject(self, request, queryset):
        queryset.update(status=MiniatureRequest.Status.REJECTED)


class PaintRangeInline(admin.TabularInline):
    model = PaintRange
    extra = 0


@admin.register(PaintBrand)
class PaintBrandAdmin(admin.ModelAdmin):
    search_fields = ["name"]
    inlines = [PaintRangeInline]


@admin.register(PaintRange)
class PaintRangeAdmin(admin.ModelAdmin):
    list_display = ["name", "brand"]
    list_filter = ["brand"]
    search_fields = ["name", "brand__name"]


@admin.register(Paint)
class PaintAdmin(admin.ModelAdmin):
    list_display = ["name", "range", "type", "hex_color", "is_active"]
    list_filter = ["range__brand", "range", "type", "is_active"]
    search_fields = ["name", "range__name", "range__brand__name"]
    autocomplete_fields = ["range"]


@admin.register(Technique)
class TechniqueAdmin(admin.ModelAdmin):
    list_display = ["name", "order", "is_active"]
    list_editable = ["order", "is_active"]
    search_fields = ["name"]


@admin.register(Tool)
class ToolAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "brand", "owner", "is_active"]
    list_filter = ["category", "is_active", ("owner", admin.EmptyFieldListFilter)]
    search_fields = ["name", "brand"]
    autocomplete_fields = ["owner"]
