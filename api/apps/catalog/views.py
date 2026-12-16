from django.db.models import CharField, OuterRef, Subquery, Value
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from . import serializers as s
from .models import (
    Faction,
    GameSystem,
    Manufacturer,
    Miniature,
    MiniatureKind,
    MiniatureRequest,
    Paint,
    Technique,
    Tool,
)

TAG = ["catalog"]


@extend_schema_view(list=extend_schema(tags=TAG), retrieve=extend_schema(tags=TAG))
class GameSystemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = GameSystem.objects.all()
    serializer_class = s.GameSystemSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


@extend_schema_view(list=extend_schema(tags=TAG), retrieve=extend_schema(tags=TAG))
class FactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Faction.objects.select_related("game_system")
    serializer_class = s.FactionSerializer
    permission_classes = [permissions.AllowAny]
    filterset_fields = ["game_system"]
    pagination_class = None


@extend_schema_view(list=extend_schema(tags=TAG), retrieve=extend_schema(tags=TAG))
class ManufacturerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Manufacturer.objects.all()
    serializer_class = s.ManufacturerSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


@extend_schema_view(list=extend_schema(tags=TAG), retrieve=extend_schema(tags=TAG))
class MiniatureKindViewSet(viewsets.ReadOnlyModelViewSet):
    """Typy figurek (Rycerz, Ork, Nieumarły…) – słownik edytowany przez admina."""

    queryset = MiniatureKind.objects.filter(is_active=True)
    serializer_class = s.MiniatureKindSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


class MiniatureFilter(filters.FilterSet):
    source = filters.ChoiceFilter(
        label="Źródło",
        choices=[("catalog", "katalog"), ("mine", "moje własne")],
        method="filter_source",
    )

    class Meta:
        model = Miniature
        fields = ["game_system", "faction", "manufacturer", "kind"]

    def filter_source(self, queryset, name, value):
        if value == "catalog":
            return queryset.filter(owner__isnull=True)
        user = self.request.user
        if user.is_authenticated:
            return queryset.filter(owner=user)
        return queryset.none()


@extend_schema_view(
    list=extend_schema(tags=TAG),
    retrieve=extend_schema(tags=TAG),
    create=extend_schema(tags=TAG, request=s.MiniatureWriteSerializer, responses={201: s.MiniatureSerializer}),
    update=extend_schema(tags=TAG, request=s.MiniatureWriteSerializer, responses={200: s.MiniatureSerializer}),
    partial_update=extend_schema(tags=TAG, request=s.MiniatureWriteSerializer, responses={200: s.MiniatureSerializer}),
    destroy=extend_schema(tags=TAG),
)
class MiniatureViewSet(viewsets.ModelViewSet):
    """Figurki z katalogu + moje własne. POST dodaje własną figurkę (widoczną tylko dla mnie).

    Wyszukiwanie: `?search=clanrat`; filtry: `game_system`, `faction`, `manufacturer`, `kind`,
    `source=catalog|mine`. Edytować i usuwać można tylko własne figurki.
    """

    serializer_class = s.MiniatureSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_class = MiniatureFilter
    search_fields = ["name", "faction__name", "game_system__name"]

    def get_queryset(self):
        return Miniature.objects.visible_to(self.request.user).select_related(
            "game_system", "faction", "manufacturer", "kind"
        )

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return s.MiniatureWriteSerializer
        return s.MiniatureSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def _read_response(self, instance, http_status):
        data = s.MiniatureSerializer(instance, context=self.get_serializer_context()).data
        return Response(data, status=http_status)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return self._read_response(serializer.instance, status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=kwargs.pop("partial", False))
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return self._read_response(serializer.instance, status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.projects.exists() or instance.shelfminiature_set.exists():
            return Response(
                {"detail": "Figurka jest używana w projekcie lub na półce – nie można jej usunąć."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        if request.method not in permissions.SAFE_METHODS and obj.owner_id != request.user.pk:
            raise PermissionDenied("Można edytować tylko własne figurki.")


@extend_schema_view(list=extend_schema(tags=TAG), retrieve=extend_schema(tags=TAG), create=extend_schema(tags=TAG))
class MiniatureRequestViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Moje zgłoszenia figurek do katalogu."""

    serializer_class = s.MiniatureRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return MiniatureRequest.objects.none()
        return MiniatureRequest.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PaintFilter(filters.FilterSet):
    brand = filters.NumberFilter(field_name="range__brand")
    range = filters.NumberFilter(field_name="range")

    class Meta:
        model = Paint
        fields = ["brand", "range", "type"]


@extend_schema_view(list=extend_schema(tags=TAG), retrieve=extend_schema(tags=TAG))
class PaintViewSet(viewsets.ReadOnlyModelViewSet):
    """Katalog farb. Wyszukiwanie: `?search=mephiston`, filtry: `brand`, `range`, `type`."""

    serializer_class = s.PaintSerializer
    permission_classes = [permissions.AllowAny]
    filterset_class = PaintFilter
    search_fields = ["name", "range__name", "range__brand__name"]

    def get_queryset(self):
        from apps.shelf.models import ShelfPaint

        queryset = Paint.objects.filter(is_active=True).select_related("range__brand")
        user = self.request.user
        if getattr(self, "swagger_fake_view", False) or not user.is_authenticated:
            return queryset.annotate(shelf_status=Value(None, output_field=CharField()))
        shelf = ShelfPaint.objects.filter(user=user, paint=OuterRef("pk")).values("status")[:1]
        return queryset.annotate(shelf_status=Subquery(shelf, output_field=CharField()))


@extend_schema_view(list=extend_schema(tags=TAG), retrieve=extend_schema(tags=TAG))
class TechniqueViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Technique.objects.filter(is_active=True)
    serializer_class = s.TechniqueSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


@extend_schema_view(
    list=extend_schema(tags=TAG),
    retrieve=extend_schema(tags=TAG),
    create=extend_schema(tags=TAG),
    update=extend_schema(tags=TAG),
    partial_update=extend_schema(tags=TAG),
    destroy=extend_schema(tags=TAG),
)
class ToolViewSet(viewsets.ModelViewSet):
    """Narzędzia z katalogu + moje własne. POST dodaje własne narzędzie; edytować/usuwać można tylko własne."""

    serializer_class = s.ToolSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ["category"]
    search_fields = ["name", "brand"]

    def get_queryset(self):
        return Tool.objects.visible_to(self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        if request.method not in permissions.SAFE_METHODS and obj.owner_id != request.user.pk:
            raise PermissionDenied("Można edytować tylko własne narzędzia.")
