from rest_framework import serializers

from apps.catalog.models import Miniature, Tool
from apps.catalog.serializers import MiniatureShelfSerializer, PaintShortSerializer, ToolSerializer

from .models import ShelfMiniature, ShelfPaint, ShelfTool


class ShelfPaintSerializer(serializers.ModelSerializer):
    paint = PaintShortSerializer(read_only=True)

    class Meta:
        model = ShelfPaint
        fields = ["paint", "status", "updated_at"]


class ShelfPaintStatusSerializer(serializers.Serializer):
    """Body `PUT /shelf/paints/{paint_id}/`."""

    status = serializers.ChoiceField(choices=ShelfPaint.Status.choices, label="Status")


class VisibleToolField(serializers.PrimaryKeyRelatedField):
    def get_queryset(self):
        return Tool.objects.visible_to(self.context["request"].user)


class VisibleMiniatureField(serializers.PrimaryKeyRelatedField):
    def get_queryset(self):
        return Miniature.objects.visible_to(self.context["request"].user)


class ShelfToolSerializer(serializers.ModelSerializer):
    tool = ToolSerializer(read_only=True)

    class Meta:
        model = ShelfTool
        fields = ["id", "tool", "quantity", "note", "updated_at"]


class ShelfToolWriteSerializer(serializers.ModelSerializer):
    tool = VisibleToolField(help_text="ID narzędzia z katalogu lub własnego (po utworzeniu nie można zmienić).")

    class Meta:
        model = ShelfTool
        fields = ["tool", "quantity", "note"]

    def validate_tool(self, tool):
        if self.instance is not None:
            return self.instance.tool  # narzędzia po utworzeniu nie zmieniamy
        user = self.context["request"].user
        if ShelfTool.objects.filter(user=user, tool=tool).exists():
            raise serializers.ValidationError("To narzędzie jest już na półce.")
        return tool


class ShelfMiniatureSerializer(serializers.ModelSerializer):
    miniature = MiniatureShelfSerializer(read_only=True)

    class Meta:
        model = ShelfMiniature
        fields = ["id", "miniature", "quantity", "status", "note", "updated_at"]


class ShelfMiniatureWriteSerializer(serializers.ModelSerializer):
    miniature = VisibleMiniatureField(help_text="ID figurki z katalogu lub własnej.")

    class Meta:
        model = ShelfMiniature
        fields = ["miniature", "quantity", "status", "note"]


class SummaryPaintsSerializer(serializers.Serializer):
    owned = serializers.IntegerField(label="Mam")
    low = serializers.IntegerField(label="Kończy się")
    wanted = serializers.IntegerField(label="Potrzebuję")


class SummaryMiniaturesSerializer(serializers.Serializer):
    unpainted = serializers.IntegerField()
    primed = serializers.IntegerField()
    in_progress = serializers.IntegerField()
    painted = serializers.IntegerField()
    total = serializers.IntegerField()


class ShelfSummarySerializer(serializers.Serializer):
    paints = SummaryPaintsSerializer()
    tools = serializers.IntegerField(help_text="Liczba wpisów narzędzi na półce.")
    miniatures = SummaryMiniaturesSerializer(help_text="Sumy ilości figurek wg statusu.")
