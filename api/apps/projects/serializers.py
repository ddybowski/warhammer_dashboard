from django.db import transaction
from django.db.models import Max
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.catalog.models import Miniature, MiniatureRequest, Paint, Technique, Tool
from apps.catalog.serializers import MiniatureShortSerializer, PaintSerializer, TechniqueSerializer, ToolSerializer

from . import services
from .models import Project, ProjectFigure, ProjectPhoto, Stage, Step, StepPaint, StepPhoto

MAX_IMAGE_MB = 10


def validate_image_size(image):
    if image.size > MAX_IMAGE_MB * 1024 * 1024:
        raise serializers.ValidationError(f"Zdjęcie może mieć maksymalnie {MAX_IMAGE_MB} MB.")
    return image


class VisibleToolsField(serializers.PrimaryKeyRelatedField):
    """Lista ID narzędzi – dozwolone tylko z katalogu lub własne użytkownika."""

    def get_queryset(self):
        return Tool.objects.visible_to(self.context["request"].user)


class VisibleMiniaturesField(serializers.PrimaryKeyRelatedField):
    """ID figurki – z katalogu albo własnej figurki użytkownika."""

    def get_queryset(self):
        return Miniature.objects.visible_to(self.context["request"].user)


# --- Zdjęcia -------------------------------------------------------------------------


class ProjectPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectPhoto
        fields = ["id", "image", "caption", "is_cover", "created_at"]
        read_only_fields = ["created_at"]

    def validate_image(self, image):
        return validate_image_size(image)


class ProjectPhotoUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectPhoto
        fields = ["id", "image", "caption", "is_cover", "created_at"]
        read_only_fields = ["image", "created_at"]


class StepPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = StepPhoto
        fields = ["id", "image", "caption", "created_at"]
        read_only_fields = ["created_at"]

    def validate_image(self, image):
        return validate_image_size(image)


# --- Figurki projektu ----------------------------------------------------------------


class ProjectFigureSerializer(serializers.ModelSerializer):
    """Figurka projektu. `is_painted` = nadpisanie albo wszystkie kroki projektu odhaczone."""

    is_painted = serializers.SerializerMethodField(help_text="Tylko do odczytu.")

    class Meta:
        model = ProjectFigure
        fields = ["id", "name", "photo", "order", "is_painted_override", "is_painted"]
        read_only_fields = ["order"]
        extra_kwargs = {
            "photo": {"required": False},
            "is_painted_override": {
                "help_text": "null = automatycznie (wszystkie kroki odhaczone); true/false = ręczne nadpisanie."
            },
        }

    def validate_photo(self, photo):
        return validate_image_size(photo) if photo else photo

    def get_is_painted(self, obj) -> bool:
        painted = self.context.get("painted_map")
        if painted is None:
            painted = services.painted_map(obj.project)
        return painted.get(obj.pk, False)


class ProjectFigureCreateSerializer(ProjectFigureSerializer):
    name = serializers.CharField(max_length=100, required=False, help_text="Domyślnie „Figurka N”.")


class FigureNameSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)


class FiguresDoneSerializer(serializers.Serializer):
    figure_ids = serializers.ListField(
        child=serializers.IntegerField(), help_text="ID figurek projektu, na których krok jest zrobiony (pełna lista)."
    )


class FiguresProgressSerializer(serializers.Serializer):
    painted = serializers.IntegerField(help_text="Liczba pomalowanych figurek")
    total = serializers.IntegerField(help_text="Liczba figurek w projekcie")


# --- Kroki ---------------------------------------------------------------------------


class StepPaintReadSerializer(serializers.ModelSerializer):
    paint = PaintSerializer(read_only=True)

    class Meta:
        model = StepPaint
        fields = ["paint", "note"]


class StepPaintWriteSerializer(serializers.Serializer):
    paint = serializers.PrimaryKeyRelatedField(queryset=Paint.objects.filter(is_active=True))
    note = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")


class StepSerializer(serializers.ModelSerializer):
    """Odczyt: pełne dane farb/techniki/narzędzi. Zapis: `technique` (id), `paints` [{paint, note}], `tools` [id]."""

    technique = serializers.PrimaryKeyRelatedField(
        queryset=Technique.objects.filter(is_active=True), allow_null=True, required=False
    )
    paints = StepPaintWriteSerializer(many=True, required=False, write_only=True)
    tools = VisibleToolsField(many=True, required=False, write_only=True)
    photos = StepPhotoSerializer(many=True, read_only=True)
    done_figures = serializers.PrimaryKeyRelatedField(
        many=True,
        read_only=True,
        help_text="ID figurek, na których krok jest zrobiony (zmiana: PUT steps/{id}/figures-done/).",
    )

    class Meta:
        model = Step
        fields = [
            "id",
            "order",
            "title",
            "technique",
            "note",
            "paints",
            "tools",
            "is_done",
            "done_figures",
            "done_at",
            "photos",
        ]
        read_only_fields = ["order", "done_at"]
        extra_kwargs = {
            "is_done": {
                "help_text": "Wyliczane z `done_figures`. Zapis (zgodność): true odhacza wszystkie, false czyści."
            }
        }

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["technique"] = TechniqueSerializer(instance.technique).data if instance.technique else None
        data["paints"] = StepPaintReadSerializer(instance.step_paints.all(), many=True).data
        data["tools"] = ToolSerializer(instance.tools.all(), many=True).data
        return data

    @transaction.atomic
    def create(self, validated_data):
        paints = validated_data.pop("paints", [])
        tools = validated_data.pop("tools", [])
        stage = validated_data["stage"]
        validated_data["order"] = (stage.steps.aggregate(m=Max("order"))["m"] or 0) + 1
        is_done = validated_data.pop("is_done", False)
        step = Step.objects.create(**validated_data)
        self._set_paints(step, paints)
        step.tools.set(tools)
        if is_done:
            services.set_step_done_all(step, True)
        return step

    @transaction.atomic
    def update(self, instance, validated_data):
        paints = validated_data.pop("paints", None)
        tools = validated_data.pop("tools", None)
        is_done = validated_data.pop("is_done", None)
        instance = super().update(instance, validated_data)
        if is_done is not None and is_done != instance.is_done:
            services.set_step_done_all(instance, is_done)
        if paints is not None:
            instance.step_paints.all().delete()
            self._set_paints(instance, paints)
        if tools is not None:
            instance.tools.set(tools)
        return instance

    @staticmethod
    def _set_paints(step, paints):
        StepPaint.objects.bulk_create(
            StepPaint(step=step, paint=item["paint"], note=item.get("note", ""), order=i)
            for i, item in enumerate(paints)
        )


# --- Etapy ---------------------------------------------------------------------------


class StageSerializer(serializers.ModelSerializer):
    steps = StepSerializer(many=True, read_only=True)

    class Meta:
        model = Stage
        fields = ["id", "name", "description", "order", "steps"]
        read_only_fields = ["order"]

    def create(self, validated_data):
        project = validated_data["project"]
        validated_data["order"] = (project.stages.aggregate(m=Max("order"))["m"] or 0) + 1
        return super().create(validated_data)


class ReorderSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), help_text="Wszystkie ID w nowej kolejności")


class CopyProjectSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, required=False, help_text="Domyślnie: „<nazwa> (kopia)”")


# --- Projekty ------------------------------------------------------------------------


class OwnerSerializer(serializers.Serializer):
    username = serializers.CharField()
    display_name = serializers.CharField()


class ProgressSerializer(serializers.Serializer):
    done = serializers.IntegerField()
    total = serializers.IntegerField()


class ProjectListSerializer(serializers.ModelSerializer):
    miniature = MiniatureShortSerializer(read_only=True)
    miniature_name = serializers.CharField(read_only=True)
    cover = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    figures_progress = serializers.SerializerMethodField()
    owner = OwnerSerializer(read_only=True)

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "miniature",
            "miniature_name",
            "quantity",
            "status",
            "visibility",
            "cover",
            "progress",
            "figures_progress",
            "owner",
            "updated_at",
        ]

    @extend_schema_field(OpenApiTypes.URI)
    def get_cover(self, obj):
        photos = list(obj.photos.all())
        if not photos:
            return None
        cover = next((p for p in photos if p.is_cover), photos[0])
        return ProjectPhotoSerializer(cover, context=self.context).data["image"]

    @extend_schema_field(ProgressSerializer)
    def get_progress(self, obj):
        steps = [step for stage in obj.stages.all() for step in stage.steps.all()]
        return {"done": sum(s.is_done for s in steps), "total": len(steps)}

    @extend_schema_field(FiguresProgressSerializer)
    def get_figures_progress(self, obj):
        return services.figures_progress(obj)


class ProjectDetailSerializer(ProjectListSerializer):
    tools = ToolSerializer(many=True, read_only=True)
    photos = ProjectPhotoSerializer(many=True, read_only=True)
    stages = StageSerializer(many=True, read_only=True)
    figures = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()
    miniature_request = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta(ProjectListSerializer.Meta):
        fields = ProjectListSerializer.Meta.fields + [
            "custom_miniature_name",
            "miniature_request",
            "description",
            "started_at",
            "finished_at",
            "tools",
            "photos",
            "stages",
            "figures",
            "is_owner",
            "copied_from",
            "created_at",
        ]

    @extend_schema_field(ProjectFigureSerializer(many=True))
    def get_figures(self, obj):
        context = {**self.context, "painted_map": services.painted_map(obj)}
        return ProjectFigureSerializer(obj.figures.all(), many=True, context=context).data

    def get_is_owner(self, obj) -> bool:
        request = self.context.get("request")
        return bool(request and request.user.pk == obj.owner_id)


class ProjectWriteSerializer(serializers.ModelSerializer):
    """Tworzenie / edycja projektu. Podaj `miniature` (id z katalogu) ALBO `custom_miniature_name`."""

    miniature = VisibleMiniaturesField(allow_null=True, required=False)
    tools = VisibleToolsField(many=True, required=False)
    request_catalog_addition = serializers.BooleanField(
        write_only=True,
        required=False,
        default=False,
        help_text="Przy własnej nazwie figurki: wyślij adminowi prośbę o dodanie jej do katalogu.",
    )
    quantity = serializers.IntegerField(
        min_value=1,
        max_value=999,
        required=False,
        help_text="Liczba figurek. Zmiana dokłada figurki „Figurka N” albo usuwa ostatnie.",
    )
    figures = FigureNameSerializer(
        many=True,
        required=False,
        write_only=True,
        allow_empty=False,
        max_length=999,
        help_text="Tylko przy tworzeniu: nazwy figurek (wtedy `quantity` = ich liczba).",
    )

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "miniature",
            "custom_miniature_name",
            "request_catalog_addition",
            "quantity",
            "figures",
            "status",
            "visibility",
            "description",
            "started_at",
            "finished_at",
            "tools",
        ]

    def validate(self, attrs):
        if self.instance and "figures" in attrs:
            raise serializers.ValidationError(
                {"figures": "Figurki istniejącego projektu edytuje się przez /api/projects/{id}/figures/."}
            )
        instance = self.instance
        miniature = attrs.get("miniature", instance.miniature if instance else None)
        custom = attrs.get("custom_miniature_name", instance.custom_miniature_name if instance else "")
        if "miniature" in attrs and attrs["miniature"] and "custom_miniature_name" not in attrs:
            custom = ""  # wybranie figurki z katalogu czyści własną nazwę
            attrs["custom_miniature_name"] = ""
        if miniature and custom:
            raise serializers.ValidationError("Podaj figurkę z katalogu albo własną nazwę – nie oba naraz.")
        if not miniature and not custom:
            raise serializers.ValidationError(
                {"miniature": "Wybierz figurkę z katalogu albo wpisz własną nazwę (custom_miniature_name)."}
            )
        if attrs.get("request_catalog_addition") and not custom:
            raise serializers.ValidationError(
                {"request_catalog_addition": "Zgłoszenie do katalogu dotyczy tylko własnej nazwy figurki."}
            )
        started = attrs.get("started_at", instance.started_at if instance else None)
        finished = attrs.get("finished_at", instance.finished_at if instance else None)
        if started and finished and finished < started:
            raise serializers.ValidationError(
                {"finished_at": "Data zakończenia nie może być wcześniejsza niż rozpoczęcia."}
            )
        return attrs

    def _request_catalog(self, project, request_flag):
        if request_flag and project.custom_miniature_name and not project.miniature_request_id:
            project.miniature_request = MiniatureRequest.objects.create(
                user=project.owner,
                name=project.custom_miniature_name,
                note=f"Zgłoszone przy tworzeniu projektu „{project.name}”.",
            )
            project.save(update_fields=["miniature_request"])

    @transaction.atomic
    def create(self, validated_data):
        request_flag = validated_data.pop("request_catalog_addition", False)
        tools = validated_data.pop("tools", [])
        figures = validated_data.pop("figures", None)
        quantity = len(figures) if figures else validated_data.get("quantity", 1)
        names = [f["name"] for f in figures] if figures else None
        project = Project(**validated_data)
        project.quantity = quantity
        project.apply_status_dates()
        project.save()
        services.add_figures(project, names or [services.default_figure_name(n) for n in range(1, quantity + 1)])
        project.tools.set(tools)
        self._request_catalog(project, request_flag)
        return project

    @transaction.atomic
    def update(self, instance, validated_data):
        request_flag = validated_data.pop("request_catalog_addition", False)
        tools = validated_data.pop("tools", None)
        quantity = validated_data.pop("quantity", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if not instance.custom_miniature_name:
            instance.miniature_request = None if instance.miniature_id else instance.miniature_request
        instance.apply_status_dates()
        instance.save()
        if quantity is not None:
            services.set_figure_count(instance, quantity)
        if tools is not None:
            instance.tools.set(tools)
        self._request_catalog(instance, request_flag)
        return instance
