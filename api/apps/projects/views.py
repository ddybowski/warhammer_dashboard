from django.db import transaction
from django.db.models import Q
from django_filters import rest_framework as filters
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.catalog.models import Tool

from . import serializers as s
from . import services
from .models import Project, ProjectFigure, ProjectPhoto, Stage, Step, StepPaint, StepPhoto

TAG = ["projects"]

STEP_PREFETCH = ["step_paints__paint__range__brand", "tools", "photos", "technique", "done_figures"]


class IsOwnerOrPublicRead(permissions.BasePermission):
    """Właściciel może wszystko; inni tylko odczyt (i kopiowanie) publicznych projektów."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if obj.owner_id == request.user.pk:
            return True
        return request.method in permissions.SAFE_METHODS or getattr(view, "action", None) == "copy"


def _reorder(queryset, ids):
    """Ustawia `order` = 1..n zgodnie z listą ID; lista musi zawierać dokładnie wszystkie elementy."""
    objects = {obj.pk: obj for obj in queryset}
    if len(ids) != len(set(ids)) or set(ids) != set(objects):
        raise ValidationError({"ids": "Lista musi zawierać dokładnie wszystkie ID, każde raz."})
    with transaction.atomic():
        for position, pk in enumerate(ids, start=1):
            if objects[pk].order != position:
                objects[pk].order = position
                objects[pk].save(update_fields=["order", "updated_at"])


class ProjectFilter(filters.FilterSet):
    class Meta:
        model = Project
        fields = ["status", "visibility"]


@extend_schema_view(
    list=extend_schema(
        tags=TAG,
        summary="Lista projektów",
        description="Domyślnie tylko moje projekty. `?scope=public` – wszystkie projekty publiczne (społeczność).",
        parameters=[
            OpenApiParameter(
                "scope", OpenApiTypes.STR, enum=["mine", "public"], description="mine (domyślnie) / public"
            )
        ],
    ),
    retrieve=extend_schema(tags=TAG, summary="Szczegóły projektu (własny lub publiczny)"),
    create=extend_schema(
        tags=TAG, summary="Utwórz projekt", request=s.ProjectWriteSerializer, responses={201: s.ProjectDetailSerializer}
    ),
    update=extend_schema(tags=TAG, request=s.ProjectWriteSerializer, responses=s.ProjectDetailSerializer),
    partial_update=extend_schema(tags=TAG, request=s.ProjectWriteSerializer, responses=s.ProjectDetailSerializer),
    destroy=extend_schema(tags=TAG, summary="Usuń projekt"),
)
class ProjectViewSet(viewsets.ModelViewSet):
    """Projekty malowania. Właściciel zarządza, inni mogą oglądać i kopiować tylko projekty publiczne."""

    permission_classes = [IsOwnerOrPublicRead]
    filterset_class = ProjectFilter
    search_fields = ["name", "custom_miniature_name", "miniature__name"]
    ordering_fields = ["updated_at", "created_at", "name"]

    def get_serializer_class(self):
        if self.action == "list":
            return s.ProjectListSerializer
        if self.action in ("create", "update", "partial_update"):
            return s.ProjectWriteSerializer
        if self.action == "copy":
            return s.CopyProjectSerializer
        if self.action == "stages":
            return s.StageSerializer
        if self.action == "stages_reorder":
            return s.ReorderSerializer
        if self.action == "photos":
            return s.ProjectPhotoSerializer
        if self.action == "figures":
            return s.ProjectFigureCreateSerializer
        if self.action == "figures_reorder":
            return s.ReorderSerializer
        return s.ProjectDetailSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Project.objects.none()
        qs = Project.objects.select_related("miniature", "owner")
        if self.action == "list":
            user = self.request.user
            if self.request.query_params.get("scope") == "public":
                qs = qs.filter(visibility=Project.Visibility.PUBLIC)
            else:
                qs = qs.filter(owner=user)
            return qs.prefetch_related("photos", "figures", "stages__steps__done_figures")
        qs = qs.filter(Q(owner=self.request.user) | Q(visibility=Project.Visibility.PUBLIC))
        return qs.prefetch_related(
            "photos",
            "tools",
            "figures",
            *(f"stages__steps__{p}" for p in STEP_PREFETCH),
        )

    def _detail(self, project, http_status=status.HTTP_200_OK):
        project = self.get_queryset().get(pk=project.pk)
        data = s.ProjectDetailSerializer(project, context=self.get_serializer_context()).data
        return Response(data, status=http_status)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save(owner=request.user)
        return self._detail(project, status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=kwargs.pop("partial", False))
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        return self._detail(project)

    @extend_schema(
        tags=TAG, summary="Skopiuj projekt", request=s.CopyProjectSerializer, responses={201: s.ProjectDetailSerializer}
    )
    @action(detail=True, methods=["post"])
    def copy(self, request, pk=None):
        """Tworzy własną, prywatną kopię projektu (własnego lub publicznego): etapy, kroki, farby, narzędzia."""
        original = self.get_object()
        serializer = s.CopyProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        visible_tools = Tool.objects.visible_to(user)
        with transaction.atomic():
            project = Project.objects.create(
                owner=user,
                name=serializer.validated_data.get("name") or f"{original.name} (kopia)",
                miniature=original.miniature,
                custom_miniature_name=original.custom_miniature_name,
                quantity=original.quantity,
                description=original.description,
                visibility=Project.Visibility.PRIVATE,
                status=Project.Status.PLANNED,
                copied_from=original,
            )
            project.tools.set(original.tools.filter(pk__in=visible_tools.values("pk")))
            services.add_figures(project, [f.name for f in original.figures.all()] or [services.default_figure_name(1)])
            for stage in original.stages.all():
                new_stage = Stage.objects.create(
                    project=project, name=stage.name, description=stage.description, order=stage.order
                )
                for step in stage.steps.all():
                    new_step = Step.objects.create(
                        stage=new_stage, order=step.order, title=step.title, technique=step.technique, note=step.note
                    )
                    StepPaint.objects.bulk_create(
                        StepPaint(step=new_step, paint=sp.paint, note=sp.note, order=sp.order)
                        for sp in step.step_paints.all()
                    )
                    new_step.tools.set(step.tools.filter(pk__in=visible_tools.values("pk")))
        return self._detail(project, status.HTTP_201_CREATED)

    @extend_schema(tags=TAG, summary="Dodaj etap", request=s.StageSerializer, responses={201: s.StageSerializer})
    @action(detail=True, methods=["post"], url_path="stages", pagination_class=None)
    def stages(self, request, pk=None):
        project = self.get_object()
        serializer = s.StageSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        serializer.save(project=project)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        tags=TAG,
        summary="Zmień kolejność etapów",
        request=s.ReorderSerializer,
        responses={200: s.StageSerializer(many=True)},
    )
    @action(detail=True, methods=["post"], url_path="stages/reorder", pagination_class=None)
    def stages_reorder(self, request, pk=None):
        project = self.get_object()
        serializer = s.ReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        _reorder(project.stages.all(), serializer.validated_data["ids"])
        stages = Stage.objects.filter(project=project).prefetch_related(*(f"steps__{p}" for p in STEP_PREFETCH))
        return Response(s.StageSerializer(stages, many=True, context=self.get_serializer_context()).data)

    @extend_schema(
        methods=["GET"],
        tags=TAG,
        summary="Figurki projektu",
        responses={200: s.ProjectFigureSerializer(many=True)},
    )
    @extend_schema(
        methods=["POST"],
        tags=TAG,
        summary="Dodaj figurkę do projektu",
        description="Tylko właściciel. Liczba sztuk projektu rośnie, a kroki projektu przestają być „zrobione”.",
        request={
            "multipart/form-data": s.ProjectFigureCreateSerializer,
            "application/json": s.ProjectFigureCreateSerializer,
        },
        responses={201: s.ProjectFigureSerializer},
    )
    @action(
        detail=True,
        methods=["get", "post"],
        url_path="figures",
        parser_classes=[JSONParser, MultiPartParser, FormParser],
        pagination_class=None,
    )
    def figures(self, request, pk=None):
        project = self.get_object()
        if request.method == "GET":
            painted = services.painted_map(project)
            serializer = s.ProjectFigureSerializer(
                project.figures.all(), many=True, context={**self.get_serializer_context(), "painted_map": painted}
            )
            return Response(serializer.data)
        serializer = s.ProjectFigureCreateSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            number = ProjectFigure.objects.filter(project=project).count() + 1
            name = serializer.validated_data.get("name") or services.default_figure_name(number)
            (figure,) = services.add_figures(project, [name])
            figure.photo = serializer.validated_data.get("photo") or figure.photo
            figure.is_painted_override = serializer.validated_data.get("is_painted_override")
            figure.save(update_fields=["photo", "is_painted_override", "updated_at"])
        project = Project.objects.prefetch_related("figures", "stages__steps__done_figures").get(pk=project.pk)
        data = s.ProjectFigureSerializer(
            figure, context={**self.get_serializer_context(), "painted_map": services.painted_map(project)}
        ).data
        return Response(data, status=status.HTTP_201_CREATED)

    @extend_schema(
        tags=TAG,
        summary="Zmień kolejność figurek",
        request=s.ReorderSerializer,
        responses={200: s.ProjectFigureSerializer(many=True)},
    )
    @action(detail=True, methods=["post"], url_path="figures/reorder", pagination_class=None)
    def figures_reorder(self, request, pk=None):
        project = self.get_object()
        serializer = s.ReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        _reorder(ProjectFigure.objects.filter(project=project), serializer.validated_data["ids"])
        project = self.get_queryset().get(pk=project.pk)
        data = s.ProjectFigureSerializer(
            project.figures.all(),
            many=True,
            context={**self.get_serializer_context(), "painted_map": services.painted_map(project)},
        ).data
        return Response(data)

    @extend_schema(
        tags=TAG,
        summary="Dodaj zdjęcie projektu",
        request={"multipart/form-data": s.ProjectPhotoSerializer},
        responses={201: s.ProjectPhotoSerializer},
    )
    @action(
        detail=True,
        methods=["post"],
        url_path="photos",
        parser_classes=[MultiPartParser, FormParser],
        pagination_class=None,
    )
    def photos(self, request, pk=None):
        """Pierwsze zdjęcie (lub z `is_cover=true`) zostaje okładką projektu."""
        project = self.get_object()
        serializer = s.ProjectPhotoSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            is_cover = serializer.validated_data.get("is_cover", False) or not project.photos.exists()
            if is_cover:
                project.photos.update(is_cover=False)
            serializer.save(project=project, is_cover=is_cover)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class _OwnedMixin:
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None


@extend_schema_view(
    retrieve=extend_schema(tags=TAG),
    update=extend_schema(tags=TAG),
    partial_update=extend_schema(tags=TAG),
    destroy=extend_schema(tags=TAG),
)
class StageViewSet(
    _OwnedMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet
):
    """Etapy moich projektów."""

    serializer_class = s.StageSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Stage.objects.none()
        return Stage.objects.filter(project__owner=self.request.user).prefetch_related(
            *(f"steps__{p}" for p in STEP_PREFETCH)
        )

    @extend_schema(tags=TAG, summary="Dodaj krok", request=s.StepSerializer, responses={201: s.StepSerializer})
    @action(detail=True, methods=["post"], url_path="steps")
    def steps(self, request, pk=None):
        stage = self.get_object()
        serializer = s.StepSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        serializer.save(stage=stage)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        tags=TAG,
        summary="Zmień kolejność kroków",
        request=s.ReorderSerializer,
        responses={200: s.StepSerializer(many=True)},
    )
    @action(detail=True, methods=["post"], url_path="steps/reorder")
    def steps_reorder(self, request, pk=None):
        stage = self.get_object()
        serializer = s.ReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        _reorder(stage.steps.all(), serializer.validated_data["ids"])
        steps = Step.objects.filter(stage=stage).prefetch_related(*STEP_PREFETCH)
        return Response(s.StepSerializer(steps, many=True, context=self.get_serializer_context()).data)


@extend_schema_view(
    retrieve=extend_schema(tags=TAG),
    update=extend_schema(tags=TAG),
    partial_update=extend_schema(tags=TAG),
    destroy=extend_schema(tags=TAG),
)
class StepViewSet(
    _OwnedMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet
):
    """Kroki moich projektów. `is_done` przełącza ukończenie (ustawia/czyści `done_at`)."""

    serializer_class = s.StepSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Step.objects.none()
        return Step.objects.filter(stage__project__owner=self.request.user).prefetch_related(*STEP_PREFETCH)

    @extend_schema(
        tags=TAG,
        summary="Ustaw figurki z odhaczonym krokiem",
        description="Ustawia dokładnie listę figurek, na których krok jest zrobiony. ID muszą należeć do projektu.",
        request=s.FiguresDoneSerializer,
        responses=s.StepSerializer,
    )
    @action(detail=True, methods=["put"], url_path="figures-done")
    def figures_done(self, request, pk=None):
        step = self.get_object()
        serializer = s.FiguresDoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = set(serializer.validated_data["figure_ids"])
        figures = list(ProjectFigure.objects.filter(project_id=step.stage.project_id, pk__in=ids))
        if len(figures) != len(ids):
            raise ValidationError({"figure_ids": "Wszystkie figurki muszą należeć do projektu tego kroku."})
        services.set_step_done_figures(step, figures)
        step = self.get_queryset().get(pk=step.pk)
        return Response(s.StepSerializer(step, context=self.get_serializer_context()).data)

    @extend_schema(
        tags=TAG,
        summary="Dodaj zdjęcie kroku",
        request={"multipart/form-data": s.StepPhotoSerializer},
        responses={201: s.StepPhotoSerializer},
    )
    @action(detail=True, methods=["post"], url_path="photos", parser_classes=[MultiPartParser, FormParser])
    def photos(self, request, pk=None):
        step = self.get_object()
        serializer = s.StepPhotoSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        serializer.save(step=step)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema_view(
    partial_update=extend_schema(tags=TAG, request=s.ProjectPhotoUpdateSerializer),
    destroy=extend_schema(tags=TAG),
)
class ProjectPhotoViewSet(_OwnedMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Zdjęcia moich projektów: zmiana podpisu / okładki, usuwanie."""

    serializer_class = s.ProjectPhotoUpdateSerializer
    http_method_names = ["patch", "delete", "options"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ProjectPhoto.objects.none()
        return ProjectPhoto.objects.filter(project__owner=self.request.user)

    @transaction.atomic
    def perform_update(self, serializer):
        photo = serializer.save()
        if serializer.validated_data.get("is_cover"):
            photo.project.photos.exclude(pk=photo.pk).update(is_cover=False)

    @transaction.atomic
    def perform_destroy(self, instance):
        project, was_cover = instance.project, instance.is_cover
        instance.delete()
        if was_cover:
            oldest = project.photos.order_by("created_at", "id").first()
            if oldest:
                oldest.is_cover = True
                oldest.save(update_fields=["is_cover", "updated_at"])


@extend_schema_view(destroy=extend_schema(tags=TAG))
class StepPhotoViewSet(_OwnedMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Zdjęcia kroków moich projektów."""

    serializer_class = s.StepPhotoSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return StepPhoto.objects.none()
        return StepPhoto.objects.filter(step__stage__project__owner=self.request.user)


@extend_schema_view(
    partial_update=extend_schema(
        tags=TAG,
        summary="Zmień figurkę projektu",
        description="Nazwa, zdjęcie (multipart) albo ręczne nadpisanie `is_painted_override` (null = automatycznie).",
        request=s.ProjectFigureSerializer,
        responses=s.ProjectFigureSerializer,
    ),
    destroy=extend_schema(
        tags=TAG,
        summary="Usuń figurkę projektu",
        description="Ostatniej figurki projektu nie da się usunąć (400). Liczba sztuk i stan kroków są przeliczane.",
    ),
)
class ProjectFigureViewSet(_OwnedMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Figurki moich projektów."""

    serializer_class = s.ProjectFigureSerializer
    http_method_names = ["patch", "delete", "options"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ProjectFigure.objects.none()
        return ProjectFigure.objects.filter(project__owner=self.request.user).select_related("project")

    def update(self, request, *args, **kwargs):
        figure = self.get_object()
        serializer = self.get_serializer(figure, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        context = {**self.get_serializer_context(), "painted_map": services.painted_map(figure.project)}
        return Response(s.ProjectFigureSerializer(figure, context=context).data)

    @transaction.atomic
    def perform_destroy(self, instance):
        project = instance.project
        if ProjectFigure.objects.filter(project=project).count() <= 1:
            raise ValidationError("Projekt musi mieć co najmniej jedną figurkę.")
        services.remove_figures(project, [instance])
