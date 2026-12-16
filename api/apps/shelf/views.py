from django.db.models import Count, Sum
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Paint, Tool
from apps.core.entitlements import Feature, has_feature

from . import serializers as s
from .models import ShelfMiniature, ShelfPaint, ShelfTool

TAG = ["shelf"]


class CharInFilter(filters.BaseInFilter, filters.CharFilter):
    """Lista wartości rozdzielona przecinkami, np. `?status=owned,low`."""


class ShelfPaintFilter(filters.FilterSet):
    status = CharInFilter(field_name="status", help_text="Jeden lub kilka statusów po przecinku: owned,low,wanted")
    brand = filters.NumberFilter(field_name="paint__range__brand")
    type = filters.ChoiceFilter(field_name="paint__type", choices=Paint.Type.choices)

    class Meta:
        model = ShelfPaint
        fields = ["status", "brand", "type"]


class ShelfToolFilter(filters.FilterSet):
    category = filters.ChoiceFilter(field_name="tool__category", choices=Tool.Category.choices)

    class Meta:
        model = ShelfTool
        fields = ["category"]


class ShelfMiniatureFilter(filters.FilterSet):
    kind = filters.NumberFilter(field_name="miniature__kind")

    class Meta:
        model = ShelfMiniature
        fields = ["status", "kind"]


PAINT_SEARCH = ["paint__name", "paint__range__brand__name", "paint__range__name"]


def user_paints(user):
    return ShelfPaint.objects.filter(user=user).select_related("paint__range__brand")


@extend_schema_view(
    list=extend_schema(tags=TAG, summary="Farby na półce"),
    update=extend_schema(
        tags=TAG,
        summary="Ustaw status farby na półce",
        description="Tworzy wpis (201) albo zmienia status (200). 404, gdy farba nie istnieje lub jest nieaktywna.",
        request=s.ShelfPaintStatusSerializer,
        responses={200: s.ShelfPaintSerializer, 201: s.ShelfPaintSerializer},
    ),
    destroy=extend_schema(tags=TAG, summary="Usuń farbę z półki („Nie mam”)"),
)
class ShelfPaintViewSet(
    mixins.ListModelMixin, mixins.DestroyModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet
):
    """Farby na półce. Adres `/{paint_id}/` używa ID farby z katalogu, nie ID wpisu."""

    serializer_class = s.ShelfPaintSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = ShelfPaintFilter
    search_fields = PAINT_SEARCH
    lookup_field = "paint_id"
    lookup_value_regex = "[0-9]+"
    http_method_names = ["get", "put", "delete", "head", "options"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ShelfPaint.objects.none()
        return user_paints(self.request.user)

    def update(self, request, *args, **kwargs):
        paint = Paint.objects.filter(pk=kwargs["paint_id"], is_active=True).first()
        if paint is None:
            return Response({"detail": "Nie znaleziono."}, status=status.HTTP_404_NOT_FOUND)
        body = s.ShelfPaintStatusSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        entry, created = ShelfPaint.objects.update_or_create(
            user=request.user, paint=paint, defaults={"status": body.validated_data["status"]}
        )
        entry = user_paints(request.user).get(pk=entry.pk)
        return Response(
            s.ShelfPaintSerializer(entry).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )


@extend_schema(tags=TAG, summary="Lista zakupów (farby: kończy się + potrzebuję)")
class ShoppingListView(generics.ListAPIView):
    serializer_class = s.ShelfPaintSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = ShelfPaintFilter
    search_fields = PAINT_SEARCH

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ShelfPaint.objects.none()
        return user_paints(self.request.user).filter(status__in=[ShelfPaint.Status.LOW, ShelfPaint.Status.WANTED])

    def list(self, request, *args, **kwargs):
        if not has_feature(request.user, Feature.SHOPPING_LIST):
            raise PermissionDenied("Lista zakupów jest dostępna w planie Pro.")
        return super().list(request, *args, **kwargs)


@extend_schema(tags=TAG, summary="Podsumowanie półki", responses=s.ShelfSummarySerializer)
class ShelfSummaryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        paints = {key: 0 for key, _ in ShelfPaint.Status.choices}
        for row in ShelfPaint.objects.filter(user=user).values("status").annotate(n=Count("pk")):
            paints[row["status"]] = row["n"]
        minis = {key: 0 for key, _ in ShelfMiniature.Status.choices}
        for row in ShelfMiniature.objects.filter(user=user).values("status").annotate(total=Sum("quantity")):
            minis[row["status"]] = row["total"] or 0
        minis["total"] = sum(minis.values())
        return Response({"paints": paints, "tools": ShelfTool.objects.filter(user=user).count(), "miniatures": minis})


class ReadWriteViewSet(viewsets.ModelViewSet):
    """ModelViewSet: zapis przez `write_serializer_class`, odpowiedzi w postaci odczytowej."""

    write_serializer_class = None
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return self.write_serializer_class
        return self.serializer_class

    def _read_response(self, instance, http_status):
        instance = self.get_queryset().get(pk=instance.pk)
        data = self.serializer_class(instance, context=self.get_serializer_context()).data
        return Response(data, status=http_status)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return self._read_response(serializer.instance, status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=kwargs.pop("partial", False))
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return self._read_response(serializer.instance, status.HTTP_200_OK)


@extend_schema_view(
    list=extend_schema(tags=TAG, summary="Narzędzia na półce"),
    retrieve=extend_schema(tags=TAG, summary="Narzędzie na półce"),
    create=extend_schema(
        tags=TAG,
        summary="Dodaj narzędzie na półkę",
        request=s.ShelfToolWriteSerializer,
        responses={201: s.ShelfToolSerializer},
    ),
    partial_update=extend_schema(
        tags=TAG,
        summary="Zmień ilość / notatkę",
        request=s.ShelfToolWriteSerializer,
        responses={200: s.ShelfToolSerializer},
    ),
    destroy=extend_schema(tags=TAG, summary="Usuń narzędzie z półki"),
)
class ShelfToolViewSet(ReadWriteViewSet):
    """Narzędzia na półce (z katalogu lub własne). Filtr: `category`; wyszukiwanie po nazwie i marce."""

    serializer_class = s.ShelfToolSerializer
    write_serializer_class = s.ShelfToolWriteSerializer
    filterset_class = ShelfToolFilter
    search_fields = ["tool__name", "tool__brand"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ShelfTool.objects.none()
        return ShelfTool.objects.filter(user=self.request.user).select_related("tool")


@extend_schema_view(
    list=extend_schema(tags=TAG, summary="Figurki na półce"),
    retrieve=extend_schema(tags=TAG, summary="Figurka na półce"),
    create=extend_schema(
        tags=TAG,
        summary="Dodaj figurkę na półkę",
        request=s.ShelfMiniatureWriteSerializer,
        responses={201: s.ShelfMiniatureSerializer},
    ),
    partial_update=extend_schema(
        tags=TAG,
        summary="Zmień ilość / status / notatkę",
        request=s.ShelfMiniatureWriteSerializer,
        responses={200: s.ShelfMiniatureSerializer},
    ),
    destroy=extend_schema(tags=TAG, summary="Usuń figurkę z półki"),
)
class ShelfMiniatureViewSet(ReadWriteViewSet):
    """Figurki na półce. Filtry: `status`, `kind`; wyszukiwanie po nazwie figurki."""

    serializer_class = s.ShelfMiniatureSerializer
    write_serializer_class = s.ShelfMiniatureWriteSerializer
    filterset_class = ShelfMiniatureFilter
    search_fields = ["miniature__name"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ShelfMiniature.objects.none()
        return ShelfMiniature.objects.filter(user=self.request.user).select_related("miniature__kind")
