from django.contrib import admin

from .models import Project, ProjectPhoto, Stage, Step, StepPaint, StepPhoto


class StageInline(admin.TabularInline):
    model = Stage
    extra = 0
    fields = ["name", "order"]
    show_change_link = True


class ProjectPhotoInline(admin.TabularInline):
    model = ProjectPhoto
    extra = 0
    fields = ["image", "caption", "is_cover"]


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "miniature_name", "status", "visibility", "updated_at"]
    list_filter = ["status", "visibility"]
    search_fields = ["name", "custom_miniature_name", "miniature__name", "owner__username", "owner__email"]
    autocomplete_fields = ["owner", "miniature", "miniature_request", "tools", "copied_from"]
    list_select_related = ["owner", "miniature"]
    inlines = [StageInline, ProjectPhotoInline]

    @admin.display(description="figurka")
    def miniature_name(self, obj):
        return obj.miniature_name


class StepInline(admin.TabularInline):
    model = Step
    extra = 0
    fields = ["order", "technique", "note", "is_done"]
    autocomplete_fields = ["technique"]
    show_change_link = True


@admin.register(Stage)
class StageAdmin(admin.ModelAdmin):
    list_display = ["name", "project", "order"]
    search_fields = ["name", "project__name"]
    autocomplete_fields = ["project"]
    inlines = [StepInline]


class StepPaintInline(admin.TabularInline):
    model = StepPaint
    extra = 0
    autocomplete_fields = ["paint"]


class StepPhotoInline(admin.TabularInline):
    model = StepPhoto
    extra = 0


@admin.register(Step)
class StepAdmin(admin.ModelAdmin):
    list_display = ["__str__", "technique", "is_done"]
    list_filter = ["is_done"]
    search_fields = ["stage__name", "stage__project__name"]
    autocomplete_fields = ["stage", "technique", "tools"]
    inlines = [StepPaintInline, StepPhotoInline]
