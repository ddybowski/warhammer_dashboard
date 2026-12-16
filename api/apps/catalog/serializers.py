from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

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


class GameSystemSerializer(serializers.ModelSerializer):
    class Meta:
        model = GameSystem
        fields = ["id", "name"]


class FactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Faction
        fields = ["id", "name", "game_system"]


class ManufacturerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manufacturer
        fields = ["id", "name"]


class MiniatureKindSerializer(serializers.ModelSerializer):
    class Meta:
        model = MiniatureKind
        fields = ["id", "name"]


class MiniatureSerializer(serializers.ModelSerializer):
    game_system = GameSystemSerializer(read_only=True, allow_null=True)
    faction = FactionSerializer(read_only=True, allow_null=True)
    manufacturer = ManufacturerSerializer(read_only=True, allow_null=True)
    kind = MiniatureKindSerializer(read_only=True, allow_null=True)
    is_custom = serializers.BooleanField(read_only=True)

    class Meta:
        model = Miniature
        fields = ["id", "name", "kind", "game_system", "faction", "manufacturer", "image", "is_custom"]


class MiniatureWriteSerializer(serializers.ModelSerializer):
    """Dodawanie / edycja własnej figurki użytkownika."""

    kind = serializers.PrimaryKeyRelatedField(
        queryset=MiniatureKind.objects.filter(is_active=True), required=False, allow_null=True
    )

    class Meta:
        model = Miniature
        fields = ["name", "kind", "game_system", "faction", "manufacturer", "image"]
        extra_kwargs = {
            "game_system": {"required": False, "allow_null": True},
            "faction": {"required": False, "allow_null": True},
            "manufacturer": {"required": False, "allow_null": True},
            "image": {"required": False},
        }

    def validate_image(self, image):
        from apps.projects.serializers import validate_image_size  # import lokalnie – unika cyklu importów

        return validate_image_size(image)

    def validate(self, attrs):
        game_system = attrs.get("game_system", getattr(self.instance, "game_system", None))
        faction = attrs.get("faction", getattr(self.instance, "faction", None))
        if game_system and faction and faction.game_system_id != game_system.pk:
            raise serializers.ValidationError({"faction": "Ta frakcja nie należy do wybranego systemu gry."})
        return attrs


class MiniatureShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Miniature
        fields = ["id", "name", "image"]


class MiniatureShelfSerializer(serializers.ModelSerializer):
    """Figurka w skrócie – używana na półce."""

    kind = MiniatureKindSerializer(read_only=True, allow_null=True)
    is_custom = serializers.BooleanField(read_only=True)

    class Meta:
        model = Miniature
        fields = ["id", "name", "image", "kind", "is_custom"]


class MiniatureRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = MiniatureRequest
        fields = ["id", "name", "game_system", "faction", "note", "status", "miniature", "admin_note", "created_at"]
        read_only_fields = ["status", "miniature", "admin_note", "created_at"]


class PaintSerializer(serializers.ModelSerializer):
    brand = serializers.CharField(source="range.brand.name", read_only=True)
    range = serializers.CharField(source="range.name", read_only=True)
    shelf_status = serializers.SerializerMethodField(help_text="Status farby na półce użytkownika (null = brak).")

    class Meta:
        model = Paint
        fields = ["id", "brand", "range", "name", "type", "hex_color", "shelf_status"]

    @extend_schema_field(
        {"type": "string", "enum": ["owned", "low", "wanted"], "nullable": True, "description": "Status na półce"}
    )
    def get_shelf_status(self, obj):
        return getattr(obj, "shelf_status", None)


class PaintShortSerializer(serializers.ModelSerializer):
    """Farba bez statusu półki (używana wewnątrz wpisów półki)."""

    brand = serializers.CharField(source="range.brand.name", read_only=True)
    range = serializers.CharField(source="range.name", read_only=True)

    class Meta:
        model = Paint
        fields = ["id", "brand", "range", "name", "type", "hex_color"]


class TechniqueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Technique
        fields = ["id", "name", "description"]


class ToolSerializer(serializers.ModelSerializer):
    is_custom = serializers.BooleanField(read_only=True)

    class Meta:
        model = Tool
        fields = ["id", "name", "category", "brand", "is_custom"]
