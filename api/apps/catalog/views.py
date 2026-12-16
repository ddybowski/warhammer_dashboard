from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, permissions, viewsets
from rest_framework.exceptions import PermissionDenied

from . import serializers as s
from .models import Faction, GameSystem, Manufacturer, Miniature, MiniatureRequest, Paint, Technique, Tool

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
class MiniatureViewSet(viewsets.ReadOnlyModelViewSet):
    """Katalog figurek (dodaje tylko admin). Wyszukiwanie: `?search=clanrat`."""

    queryset = Miniature.objects.filter(is_active=True).select_related("game_system", "faction", "manufacturer")
    serializer_class = s.MiniatureSerializer
    permission_classes = [permissions.AllowAny]
    filterset_fields = ["game_system", "faction", "manufacturer"]
    search_fields = ["name", "faction__name", "game_system__name"]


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

    queryset = Paint.objects.filter(is_active=True).select_related("range__brand")
    serializer_class = s.PaintSerializer
    permission_classes = [permissions.AllowAny]
    filterset_class = PaintFilter
    search_fields = ["name", "range__name", "range__brand__name"]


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
