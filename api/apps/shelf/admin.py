from django.contrib import admin

from .models import ShelfMiniature, ShelfPaint, ShelfTool


@admin.register(ShelfPaint)
class ShelfPaintAdmin(admin.ModelAdmin):
    list_display = ["user", "paint", "status", "updated_at"]
    list_filter = ["status"]
    raw_id_fields = ["user", "paint"]


@admin.register(ShelfTool)
class ShelfToolAdmin(admin.ModelAdmin):
    list_display = ["user", "tool", "quantity", "note"]
    list_filter = ["tool__category"]
    raw_id_fields = ["user", "tool"]


@admin.register(ShelfMiniature)
class ShelfMiniatureAdmin(admin.ModelAdmin):
    list_display = ["user", "miniature", "quantity", "status", "updated_at"]
    list_filter = ["status"]
    raw_id_fields = ["user", "miniature"]
